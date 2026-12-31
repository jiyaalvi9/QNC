package com.example.hospitalqueue;

import android.os.Bundle;
import android.view.View;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.TextView;
import androidx.appcompat.app.AppCompatActivity;

public class PatientActivity extends AppCompatActivity {

    // The code printed at each counter. Later it can be a QR code.
    private static final String[] CODES = {"", "OPD-1", "PHARMACY-1"};

    private LinearLayout areaList;
    private TextView tvMessage;
    private String message = "";

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setContentView(R.layout.activity_patient);
        QueueStore.init(this);

        areaList = findViewById(R.id.areaList);
        tvMessage = findViewById(R.id.tvMessage);
        findViewById(R.id.tvSignOut).setOnClickListener(v -> finish());
    }

    @Override
    protected void onResume() {
        super.onResume();
        show();
    }

    private void show() {
        String[] names = {getString(R.string.emergency), getString(R.string.opd), getString(R.string.pharmacy)};
        areaList.removeAllViews();

        for (int area = 1; area <= 2; area++) {   // patients use OPD and Pharmacy
            final int a = area;
            View row = getLayoutInflater().inflate(R.layout.item_patient_area, areaList, false);

            ((TextView) row.findViewById(R.id.tvPName)).setText(names[a]);
            ((TextView) row.findViewById(R.id.tvPWait))
                    .setText(getString(R.string.about_wait, QueueStore.getWait(a)));
            ((TextView) row.findViewById(R.id.tvPCount))
                    .setText(String.valueOf(QueueStore.getPeople(a)));

            int mine = QueueStore.getMyToken(a);
            if (mine == 0) {
                Button btnGet = row.findViewById(R.id.btnGet);
                btnGet.setVisibility(View.VISIBLE);
                btnGet.setText(getString(R.string.get_token, names[a]));
                btnGet.setOnClickListener(v -> {
                    QueueStore.takeMyToken(a);
                    message = "";
                    show();
                });
            } else {
                row.findViewById(R.id.tokenCard).setVisibility(View.VISIBLE);
                ((TextView) row.findViewById(R.id.tvTokenLabel)).setText(getString(R.string.your_token, names[a]));
                ((TextView) row.findViewById(R.id.tvToken)).setText(String.valueOf(mine));

                TextView info = row.findViewById(R.id.tvTokenInfo);
                if (mine == QueueStore.getServing(a)) {
                    info.setText(R.string.your_turn);
                } else {
                    info.setText(getString(R.string.serving_ahead,
                            QueueStore.getServing(a), QueueStore.getAhead(a, mine)));
                }

                EditText etCode = row.findViewById(R.id.etCode);
                etCode.setVisibility(View.VISIBLE);
                Button btnCheckIn = row.findViewById(R.id.btnCheckIn);
                btnCheckIn.setVisibility(View.VISIBLE);
                btnCheckIn.setOnClickListener(v -> {
                    String code = etCode.getText().toString().trim();
                    if (!code.equalsIgnoreCase(CODES[a])) {
                        message = getString(R.string.msg_bad_code);
                    } else if (QueueStore.checkIn(a, mine)) {
                        message = getString(R.string.msg_checked_in);
                    } else {
                        message = getString(R.string.msg_not_turn);
                    }
                    show();
                });
            }
            areaList.addView(row);
        }

        tvMessage.setText(message);
        tvMessage.setVisibility(message.isEmpty() ? View.GONE : View.VISIBLE);
    }
}