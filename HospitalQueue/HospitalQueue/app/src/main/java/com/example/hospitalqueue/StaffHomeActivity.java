package com.example.hospitalqueue;

import android.content.Intent;
import android.os.Bundle;
import android.view.View;
import android.widget.LinearLayout;
import android.widget.TextView;
import androidx.appcompat.app.AppCompatActivity;

public class StaffHomeActivity extends AppCompatActivity {

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setContentView(R.layout.activity_staff_home);
        QueueStore.init(this);

        ((TextView) findViewById(R.id.tvNavHome)).setTextColor(getColor(R.color.teal));
        findViewById(R.id.tvNavAlerts).setOnClickListener(v ->
                startActivity(new Intent(this, AlertsActivity.class)));
        findViewById(R.id.tvNavAssistant).setOnClickListener(v ->
                startActivity(new Intent(this, AssistantActivity.class)));
    }

    @Override
    protected void onResume() {
        super.onResume();
        showAreas();   // refresh the numbers whenever this screen comes back
    }

    private void showAreas() {
        String[] names = {getString(R.string.emergency), getString(R.string.opd), getString(R.string.pharmacy)};
        LinearLayout list = findViewById(R.id.areaList);
        list.removeAllViews();
        int total = 0, waitSum = 0;

        for (int i = 0; i < names.length; i++) {
            int people = QueueStore.getPeople(i);
            int wait = QueueStore.getWait(i);
            int limit = QueueStore.getLimit(i);
            total += people;
            waitSum += wait;

            View row = getLayoutInflater().inflate(R.layout.item_area, list, false);
            ((TextView) row.findViewById(R.id.tvAreaName)).setText(names[i]);
            ((TextView) row.findViewById(R.id.tvAreaDetail))
                    .setText(getString(R.string.area_detail, people, wait));

            TextView pill = row.findViewById(R.id.tvLevel);
            if (people > limit) {
                pill.setText(R.string.level_high);
                pill.setBackgroundResource(R.drawable.pill_high);
                pill.setTextColor(getColor(R.color.red_text));
            } else if (people * 2 > limit) {
                pill.setText(R.string.level_medium);
                pill.setBackgroundResource(R.drawable.pill_medium);
                pill.setTextColor(getColor(R.color.amber_text));
            } else {
                pill.setText(R.string.level_low);
                pill.setBackgroundResource(R.drawable.pill_low);
                pill.setTextColor(getColor(R.color.green_text));
            }

            final int area = i;
            row.setOnClickListener(v -> {
                Intent intent = new Intent(this, QueueDetailActivity.class);
                intent.putExtra("area", area);
                startActivity(intent);
            });
            list.addView(row);
        }

        ((TextView) findViewById(R.id.tvTotal)).setText(String.valueOf(total));
        ((TextView) findViewById(R.id.tvAvgWait))
                .setText(String.valueOf(Math.round((float) waitSum / names.length)));
    }
}