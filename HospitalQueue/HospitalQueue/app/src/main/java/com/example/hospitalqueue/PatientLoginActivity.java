package com.example.hospitalqueue;

import android.content.Intent;
import android.os.Bundle;
import android.view.View;
import android.widget.EditText;
import android.widget.TextView;
import androidx.appcompat.app.AppCompatActivity;

public class PatientLoginActivity extends AppCompatActivity {

    private EditText etEmail, etPassword;
    private TextView tvError;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setContentView(R.layout.activity_patient_login);

        etEmail = findViewById(R.id.etEmail);
        etPassword = findViewById(R.id.etPassword);
        tvError = findViewById(R.id.tvError);

        findViewById(R.id.tvBack).setOnClickListener(v -> finish());

        findViewById(R.id.btnSignIn).setOnClickListener(v -> {
            if (hasEmptyFields()) return;
            String email = etEmail.getText().toString();
            String password = etPassword.getText().toString();
            if (UserStore.checkLogin(this, email, password, "patient")) {
                openPatientScreen();
            } else {
                showError(R.string.wrong_login);
            }
        });

        findViewById(R.id.btnCreate).setOnClickListener(v -> {
            if (hasEmptyFields()) return;
            int error = UserStore.registerPatient(this,
                    etEmail.getText().toString(), etPassword.getText().toString());
            if (error == 0) {
                openPatientScreen();
            } else {
                showError(error);
            }
        });
    }

    private boolean hasEmptyFields() {
        tvError.setVisibility(View.GONE);
        boolean emailEmpty = etEmail.getText().toString().trim().isEmpty();
        if (emailEmpty) {
            etEmail.setError(getString(R.string.fill_all));
        }
        boolean passwordEmpty = etPassword.getText().toString().isEmpty();
        if (passwordEmpty) {
            etPassword.setError(getString(R.string.fill_all));
        }
        return emailEmpty || passwordEmpty;
    }

    private void showError(int messageId) {
        tvError.setText(messageId);
        tvError.setVisibility(View.VISIBLE);
    }

    private void openPatientScreen() {
        startActivity(new Intent(this, PatientActivity.class));
        finish();
    }
}