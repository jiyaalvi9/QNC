package com.example.hospitalqueue;

import android.os.Bundle;
import android.view.View;
import android.widget.EditText;
import android.widget.TextView;
import androidx.appcompat.app.AppCompatActivity;

public class StaffLoginActivity extends AppCompatActivity {


    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setContentView(R.layout.activity_staff_login);

        EditText etEmail = findViewById(R.id.etEmail);
        EditText etPassword = findViewById(R.id.etPassword);
        EditText etKey = findViewById(R.id.etKey);
        TextView tvError = findViewById(R.id.tvError);

        findViewById(R.id.tvBack).setOnClickListener(v -> finish());

        findViewById(R.id.btnSignIn).setOnClickListener(v -> {
            tvError.setVisibility(View.GONE);
            String email = etEmail.getText().toString().trim();
            String password = etPassword.getText().toString();
            String key = etKey.getText().toString().trim();

            boolean empty = false;
            if (email.isEmpty()) { etEmail.setError(getString(R.string.fill_all)); empty = true; }
            if (password.isEmpty()) { etPassword.setError(getString(R.string.fill_all)); empty = true; }
            if (key.isEmpty()) { etKey.setError(getString(R.string.fill_all)); empty = true; }
            if (empty) return;

            if (UserStore.checkLogin(this, email, password, "staff") && UserStore.staffKeyOk(key)) {
                startActivity(new android.content.Intent(this, StaffHomeActivity.class));
                finish();
            } else {
                tvError.setVisibility(View.VISIBLE);
            }
        });
    }
}