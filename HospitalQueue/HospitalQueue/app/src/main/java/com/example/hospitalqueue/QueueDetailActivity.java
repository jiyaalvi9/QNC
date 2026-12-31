package com.example.hospitalqueue;

import android.os.Bundle;
import android.view.View;
import android.view.ViewGroup;
import android.widget.LinearLayout;
import android.widget.TextView;
import androidx.appcompat.app.AppCompatActivity;
import java.util.ArrayList;
import android.widget.EditText;
import android.content.Intent;

public class QueueDetailActivity extends AppCompatActivity {

    private int area;
    private LinearLayout tokenList;
    private TextView tvNowServing, tvNoTokens, tvInQueue, tvWaitBig;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setContentView(R.layout.activity_queue_detail);
        QueueStore.init(this);

        area = getIntent().getIntExtra("area", 1);
        String[] names = {getString(R.string.emergency), getString(R.string.opd), getString(R.string.pharmacy)};

        tvInQueue = findViewById(R.id.tvInQueue);
        tvWaitBig = findViewById(R.id.tvWaitBig);
        ((TextView) findViewById(R.id.tvAreaTitle)).setText(names[area]);
        findViewById(R.id.tvBack).setOnClickListener(v -> finish());
        if (area != 0) findViewById(R.id.tvCameraBox).setVisibility(View.GONE);

        // Sample history: the queue slowly grows to today's number
        int people = QueueStore.getPeople(area);
        int[] history = new int[7];
        for (int k = 0; k < history.length; k++) {
            history[k] = Math.round(people * (0.4f + 0.6f * k / 6));
        }
        float density = getResources().getDisplayMetrics().density;
        ((LinearLayout) findViewById(R.id.chartContainer)).addView(
                new LineChartView(this, history),
                new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, (int) (100 * density)));
        ((TextView) findViewById(R.id.tvChartStart)).setText(getString(R.string.chart_start, history[0]));
        ((TextView) findViewById(R.id.tvChartNow)).setText(getString(R.string.chart_now, people));

        View btnNext = findViewById(R.id.btnNext);
        if (area == 0) {
            findViewById(R.id.tokenSection).setVisibility(View.GONE);
            findViewById(R.id.tvEmergencyNote).setVisibility(View.VISIBLE);
            btnNext.setVisibility(View.GONE);
            tvInQueue.setText(String.valueOf(people));
            tvWaitBig.setText(getString(R.string.min_value, QueueStore.getWait(area)));
            QueueStore.setEmergencyCount(people);
            findViewById(R.id.emergencySection).setVisibility(View.VISIBLE);
            EditText etCount = findViewById(R.id.etCount);
            etCount.setText(String.valueOf(people));
            findViewById(R.id.btnUpdateCount).setOnClickListener(v -> {
                String text = etCount.getText().toString().trim();
                if (text.isEmpty()) {
                    etCount.setError(getString(R.string.fill_all));
                    return;
                }
                int count = Integer.parseInt(text);
                QueueStore.setEmergencyCount(count);
                tvInQueue.setText(String.valueOf(count));
                tvWaitBig.setText(getString(R.string.min_value, QueueStore.getWait(0)));
            });
            findViewById(R.id.btnCamera).setOnClickListener(v ->
                    startActivity(new Intent(this, CameraCountActivity.class)));
            findViewById(R.id.tvCameraBox).setOnClickListener(v ->
                    startActivity(new Intent(QueueDetailActivity.this,
                            CameraCountActivity.class)));
            return;
        }

        tokenList = findViewById(R.id.tokenList);
        tvNowServing = findViewById(R.id.tvNowServing);
        tvNoTokens = findViewById(R.id.tvNoTokens);
        renderTokens();
        TextView tvIssued = findViewById(R.id.tvIssued);
        findViewById(R.id.btnIssue).setOnClickListener(v -> {
            int number = QueueStore.takeToken(area);
            tvIssued.setText(getString(R.string.issued_msg, number));
            tvIssued.setVisibility(View.VISIBLE);
            renderTokens();
        });

        btnNext.setOnClickListener(v -> {
            QueueStore.callNext(area);
            renderTokens();
        });
    }
    @Override
    protected void onResume() {
        super.onResume();
        if (area == 0 && tvInQueue != null) {
            int count = QueueStore.getPeople(0);
            tvInQueue.setText(String.valueOf(count));
            tvWaitBig.setText(getString(R.string.min_value, QueueStore.getWait(0)));
            ((android.widget.EditText) findViewById(R.id.etCount)).setText(String.valueOf(count));
        }
    }

    private void renderTokens() {
        tvNowServing.setText(getString(R.string.now_serving, QueueStore.getServing(area)));
        tvInQueue.setText(String.valueOf(QueueStore.getPeople(area)));
        tvWaitBig.setText(getString(R.string.min_value, QueueStore.getWait(area)));

        ArrayList<Integer> waiting = QueueStore.getWaiting(area);
        tokenList.removeAllViews();
        tvNoTokens.setVisibility(waiting.isEmpty() ? View.VISIBLE : View.GONE);

        for (int token : waiting) {
            TextView row = (TextView) getLayoutInflater().inflate(R.layout.item_token, tokenList, false);
            if (QueueStore.isEarly(area, token)) {
                row.setText(getString(R.string.token_early, token));
                row.setBackgroundResource(R.drawable.card_red);
                row.setTextColor(getColor(R.color.red_text));
            } else {
                row.setText(getString(R.string.token_waiting, token));
            }
            tokenList.addView(row);
        }
    }
}