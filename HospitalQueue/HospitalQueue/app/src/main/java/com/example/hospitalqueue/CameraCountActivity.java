package com.example.hospitalqueue;

import android.Manifest;
import android.content.pm.PackageManager;
import android.graphics.Bitmap;
import android.graphics.Matrix;
import android.graphics.RectF;
import android.os.Bundle;
import android.widget.FrameLayout;
import android.widget.TextView;
import androidx.activity.result.ActivityResultLauncher;
import androidx.activity.result.contract.ActivityResultContracts;
import androidx.appcompat.app.AppCompatActivity;
import androidx.camera.core.CameraSelector;
import androidx.camera.core.ImageAnalysis;
import androidx.camera.core.ImageProxy;
import androidx.camera.core.Preview;
import androidx.camera.lifecycle.ProcessCameraProvider;
import androidx.camera.view.PreviewView;
import androidx.core.content.ContextCompat;
import com.google.common.util.concurrent.ListenableFuture;
import com.google.mediapipe.framework.image.BitmapImageBuilder;
import com.google.mediapipe.tasks.components.containers.Detection;
import com.google.mediapipe.tasks.core.BaseOptions;
import com.google.mediapipe.tasks.vision.core.RunningMode;
import com.google.mediapipe.tasks.vision.objectdetector.ObjectDetector;
import com.google.mediapipe.tasks.vision.objectdetector.ObjectDetectorResult;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

public class CameraCountActivity extends AppCompatActivity {

    private PreviewView previewView;
    private BoxOverlayView overlay;
    private TextView tvCount, tvStatus;
    private ObjectDetector detector;
    private final ExecutorService executor = Executors.newSingleThreadExecutor();

    private final ArrayDeque<Integer> recent = new ArrayDeque<>();
    private int lastSaved = -1;
    private long lastSavedAt = 0;

    private final ActivityResultLauncher<String> permissionLauncher =
            registerForActivityResult(new ActivityResultContracts.RequestPermission(), granted -> {
                if (granted) {
                    startCamera();
                } else {
                    tvStatus.setText(R.string.camera_denied);
                }
            });

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setContentView(R.layout.activity_camera_count);
        QueueStore.init(this);

        previewView = findViewById(R.id.previewView);
        previewView.setScaleType(PreviewView.ScaleType.FIT_CENTER);
        overlay = new BoxOverlayView(this);
        ((FrameLayout) findViewById(R.id.cameraContainer)).addView(overlay);
        tvCount = findViewById(R.id.tvCount);
        tvStatus = findViewById(R.id.tvStatus);
        tvCount.setText(getString(R.string.camera_count, 0));
        findViewById(R.id.tvBack).setOnClickListener(v -> finish());

        try {
            BaseOptions baseOptions = BaseOptions.builder()
                    .setModelAssetPath("efficientdet_lite0.tflite")
                    .build();
            ObjectDetector.ObjectDetectorOptions options = ObjectDetector.ObjectDetectorOptions.builder()
                    .setBaseOptions(baseOptions)
                    .setRunningMode(RunningMode.IMAGE)
                    .setScoreThreshold(0.4f)
                    .setMaxResults(50)
                    .build();
            detector = ObjectDetector.createFromOptions(this, options);
        } catch (Exception e) {
            tvStatus.setText(R.string.camera_model_error);
            return;
        }

        if (ContextCompat.checkSelfPermission(this, Manifest.permission.CAMERA)
                == PackageManager.PERMISSION_GRANTED) {
            startCamera();
        } else {
            permissionLauncher.launch(Manifest.permission.CAMERA);
        }
    }

    private void startCamera() {
        ListenableFuture<ProcessCameraProvider> future = ProcessCameraProvider.getInstance(this);
        future.addListener(() -> {
            try {
                ProcessCameraProvider provider = future.get();

                Preview preview = new Preview.Builder().build();
                preview.setSurfaceProvider(previewView.getSurfaceProvider());

                ImageAnalysis analysis = new ImageAnalysis.Builder()
                        .setBackpressureStrategy(ImageAnalysis.STRATEGY_KEEP_ONLY_LATEST)
                        .setOutputImageFormat(ImageAnalysis.OUTPUT_IMAGE_FORMAT_RGBA_8888)
                        .build();
                analysis.setAnalyzer(executor, this::analyze);

                provider.unbindAll();
                provider.bindToLifecycle(this, CameraSelector.DEFAULT_BACK_CAMERA, preview, analysis);
            } catch (Exception e) {
                tvStatus.setText(R.string.camera_denied);
            }
        }, ContextCompat.getMainExecutor(this));
    }

    // Runs on a background thread, once per camera frame
    private void analyze(ImageProxy image) {
        try (image) {
            if (detector == null) return;

            Bitmap bitmap = Bitmap.createBitmap(image.getWidth(), image.getHeight(), Bitmap.Config.ARGB_8888);
            bitmap.copyPixelsFromBuffer(image.getPlanes()[0].getBuffer());

            int rotation = image.getImageInfo().getRotationDegrees();
            Bitmap processedBitmap = bitmap;
            if (rotation != 0) {
                Matrix matrix = new Matrix();
                matrix.postRotate(rotation);
                processedBitmap = Bitmap.createBitmap(bitmap, 0, 0, bitmap.getWidth(), bitmap.getHeight(), matrix, true);
            }

            ObjectDetectorResult result = detector.detect(new BitmapImageBuilder(processedBitmap).build());
            List<RectF> boxes = new ArrayList<>();
            for (Detection detection : result.detections()) {
                if (!detection.categories().isEmpty()
                        && "person".equals(detection.categories().get(0).categoryName())) {
                    boxes.add(detection.boundingBox());
                }
            }

            final int width = processedBitmap.getWidth();
            final int height = processedBitmap.getHeight();
            final int steady = steadyCount(boxes.size());
            runOnUiThread(() -> {
                overlay.setBoxes(boxes, width, height);
                tvCount.setText(getString(R.string.camera_count, steady));
                saveCount(steady);
            });
        } catch (Exception e) {
            // skip this frame
        }
    }

    // Uses the middle value of the last 5 frames, so the number does not jump around
    private int steadyCount(int count) {
        recent.addLast(count);
        if (recent.size() > 5) recent.removeFirst();
        List<Integer> sorted = new ArrayList<>(recent);
        Collections.sort(sorted);
        return sorted.get(sorted.size() / 2);
    }

    // Saves the number as the Emergency count, at most once every 2 seconds
    private void saveCount(int count) {
        long now = System.currentTimeMillis();
        if (count != lastSaved && now - lastSavedAt > 2000) {
            QueueStore.setEmergencyCount(count);
            lastSaved = count;
            lastSavedAt = now;
        }
    }

    @Override
    protected void onDestroy() {
        super.onDestroy();
        if (detector != null) {
            executor.execute(detector::close);
        }
        executor.shutdown();
    }
}