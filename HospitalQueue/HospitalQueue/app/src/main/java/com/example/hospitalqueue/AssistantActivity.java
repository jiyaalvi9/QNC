package com.example.hospitalqueue;

import android.content.Intent;
import android.os.Bundle;
import android.view.View;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import androidx.appcompat.app.AppCompatActivity;

public class AssistantActivity extends AppCompatActivity {

    // Numbers come from QueueStore.
    private String[] names;

    private LinearLayout chatList;
    private ScrollView chatScroll;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setContentView(R.layout.activity_assistant);
        QueueStore.init(this);

        names = new String[]{getString(R.string.emergency), getString(R.string.opd), getString(R.string.pharmacy)};
        chatList = findViewById(R.id.chatList);
        chatScroll = findViewById(R.id.chatScroll);
        EditText etQuestion = findViewById(R.id.etQuestion);

        addBubble(false, getString(R.string.assistant_hello));

        findViewById(R.id.btnSend).setOnClickListener(v -> {
            String question = etQuestion.getText().toString().trim();
            if (question.isEmpty()) return;
            addBubble(true, question);
            etQuestion.setText("");
            addBubble(false, answer(question));
        });

        ((TextView) findViewById(R.id.tvNavAssistant)).setTextColor(getColor(R.color.teal));
        findViewById(R.id.tvNavHome).setOnClickListener(v -> {
            Intent intent = new Intent(this, StaffHomeActivity.class);
            intent.addFlags(Intent.FLAG_ACTIVITY_CLEAR_TOP | Intent.FLAG_ACTIVITY_SINGLE_TOP);
            startActivity(intent);
        });
        findViewById(R.id.tvNavAlerts).setOnClickListener(v -> {
            Intent intent = new Intent(this, AlertsActivity.class);
            intent.addFlags(Intent.FLAG_ACTIVITY_CLEAR_TOP | Intent.FLAG_ACTIVITY_SINGLE_TOP);
            startActivity(intent);
        });
    }

    private void addBubble(boolean fromMe, String text) {
        int layout = fromMe ? R.layout.item_bubble_me : R.layout.item_bubble_bot;
        TextView bubble = (TextView) getLayoutInflater().inflate(layout, chatList, false);
        bubble.setText(text);
        chatList.addView(bubble);
        chatScroll.post(() -> chatScroll.fullScroll(View.FOCUS_DOWN));
    }

    private String answer(String question) {
        int[] people = new int[names.length];
        int[] wait = new int[names.length];
        int[] limit = new int[names.length];
        for (int i = 0; i < names.length; i++) {
            people[i] = QueueStore.getPeople(i);
            wait[i] = QueueStore.getWait(i);
            limit[i] = QueueStore.getLimit(i);
        }
        String text = question.toLowerCase();

        // 1. The question names one or more areas
        StringBuilder named = new StringBuilder();
        for (int i = 0; i < names.length; i++) {
            if (text.contains(names[i].toLowerCase())) {
                if (named.length() > 0) named.append(" ");
                named.append(getString(R.string.ans_area, names[i], people[i], wait[i]));
            }
        }
        if (named.length() > 0) return named.toString();

        // 2. Which area is busiest (compared with its own limit)
        if (hasAny(text, "busy", "busiest", "crowd", "most", "worst", "help")) {
            int best = 0;
            for (int i = 1; i < names.length; i++) {
                if ((float) people[i] / limit[i] > (float) people[best] / limit[best]) best = i;
            }
            return getString(R.string.ans_busiest, names[best], people[best], wait[best]);
        }

        // 3. Totals
        if (hasAny(text, "total", "how many", "wait")) {
            int total = 0;
            for (int p : people) total += p;
            return getString(R.string.ans_total, total);
        }

        return getString(R.string.assistant_hello);
    }

    private boolean hasAny(String text, String... words) {
        for (String word : words) {
            if (text.contains(word)) return true;
        }
        return false;
    }
}