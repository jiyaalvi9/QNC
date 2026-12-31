package com.example.hospitalqueue;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.RectF;
import android.view.View;
import androidx.annotation.NonNull;
import java.util.ArrayList;
import java.util.List;

// Draws a green box around each detected person, on top of the camera preview.
@SuppressWarnings("unused")
public class BoxOverlayView extends View {
    private final Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private List<RectF> boxes = new ArrayList<>();
    private int imageWidth = 1;
    private int imageHeight = 1;

    public BoxOverlayView(Context context) {
        super(context);
        paint.setColor(Color.rgb(0, 220, 120));
        paint.setStyle(Paint.Style.STROKE);
        paint.setStrokeWidth(3 * context.getResources().getDisplayMetrics().density);
    }

    @SuppressWarnings("unused")
    public void setBoxes(List<RectF> boxes, int imageWidth, int imageHeight) {
        this.boxes = boxes;
        this.imageWidth = imageWidth;
        this.imageHeight = imageHeight;
        invalidate();
    }

    @Override
    protected void onDraw(@NonNull Canvas canvas) {
        super.onDraw(canvas);
        // The preview is shown "fit to screen", so use the same scale and offset here
        float scale = Math.min((float) getWidth() / imageWidth, (float) getHeight() / imageHeight);
        float offsetX = (getWidth() - imageWidth * scale) / 2f;
        float offsetY = (getHeight() - imageHeight * scale) / 2f;
        for (RectF box : boxes) {
            canvas.drawRect(box.left * scale + offsetX, box.top * scale + offsetY,
                    box.right * scale + offsetX, box.bottom * scale + offsetY, paint);
        }
    }
}
