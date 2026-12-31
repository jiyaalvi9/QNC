package com.example.hospitalqueue;
import android.content.Intent;
import android.os.Bundle;
import android.view.View;
import android.widget.LinearLayout;
import android.widget.TextView;
import androidx.appcompat.app.AppCompatActivity;
import java.util.ArrayList;

public class AlertsActivity extends AppCompatActivity {

    private LinearLayout list;
    private String[] names;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setContentView(R.layout.activity_alerts);
        QueueStore.init(this);

        names = new String[]{getString(R.string.emergency), getString(R.string.opd), getString(R.string.pharmacy)};
        list = findViewById(R.id.alertList);

        ((TextView) findViewById(R.id.tvNavAlerts)).setTextColor(getColor(R.color.teal));
        findViewById(R.id.tvNavHome).setOnClickListener(v -> {
            Intent intent = new Intent(this, StaffHomeActivity.class);
            intent.addFlags(Intent.FLAG_ACTIVITY_CLEAR_TOP | Intent.FLAG_ACTIVITY_SINGLE_TOP);
            startActivity(intent);
        });
        findViewById(R.id.tvNavAssistant).setOnClickListener(v ->
                startActivity(new Intent(this, AssistantActivity.class)));
    }

    @Override
    protected void onResume() {
        super.onResume();
        show();
    }

    private void show() {
        list.removeAllViews();
        int shown = 0;

        // 1. Patients who checked in before their turn (newest first)
        ArrayList<long[]> outOfTurn = QueueStore.getOutOfTurnAlerts();
        for (int i = outOfTurn.size() - 1; i >= 0; i--) {
            long[] alert = outOfTurn.get(i);
            int area = (int) alert[0];
            final int index = i;
            View row = addAlert(0,
                    getString(R.string.alert_oot_title_fmt, names[area]),
                    getString(R.string.alert_oot_text_fmt, (int) alert[1], (int) alert[2]),
                    alert[3], area);
            TextView dismiss = row.findViewById(R.id.tvAlertDismiss);
            dismiss.setVisibility(View.VISIBLE);
            dismiss.setOnClickListener(v -> {
                QueueStore.dismissOutOfTurn(index);
                show();
            });
            shown++;
        }

        // 2. Areas with too many people
        for (int area = 0; area < names.length; area++) {
            int people = QueueStore.getPeople(area);
            int limit = QueueStore.getLimit(area);
            if (people > limit) {
                addAlert(0, getString(R.string.alert_over_title, names[area]),
                        getString(R.string.alert_over_text, people, limit), 0, area);
                shown++;
            }
        }

        // 3. Queues that grew fast in the last 10 minutes
        for (int area = 1; area < names.length; area++) {
            int arrivals = QueueStore.getRecentArrivals(area);
            if (arrivals >= 5) {
                addAlert(1, getString(R.string.alert_growing_title, names[area]),
                        getString(R.string.alert_growing_text, arrivals), 0, area);
                shown++;
            }
        }

        if (shown == 0) {
            TextView empty = new TextView(this);
            empty.setText(R.string.no_alerts);
            empty.setTextColor(getColor(R.color.text_muted));
            list.addView(empty);
        }
    }

    // kind: 0 = red, 1 = amber. time: 0 = do not show a time.
    private View addAlert(int kind, String titleText, String bodyText, long time, final int area) {
        View row = getLayoutInflater().inflate(R.layout.item_alert, list, false);
        TextView title = row.findViewById(R.id.tvAlertTitle);
        TextView text = row.findViewById(R.id.tvAlertText);
        TextView timeView = row.findViewById(R.id.tvAlertTime);

        title.setText(titleText);
        text.setText(bodyText);
        if (time == 0) {
            timeView.setVisibility(View.GONE);
        } else {
            long minutes = (System.currentTimeMillis() - time) / 60000;
            timeView.setText(minutes < 1 ? getString(R.string.just_now)
                    : getString(R.string.min_ago, (int) minutes));
        }

        if (kind == 0) {
            row.setBackgroundResource(R.drawable.card_red);
            title.setTextColor(getColor(R.color.red_text));
        } else {
            row.setBackgroundResource(R.drawable.card_amber);
            title.setTextColor(getColor(R.color.amber_text));
        }

        row.setOnClickListener(v -> {
            Intent intent = new Intent(this, QueueDetailActivity.class);
            intent.putExtra("area", area);
            startActivity(intent);
        });
        list.addView(row);
        return row;
    }
}