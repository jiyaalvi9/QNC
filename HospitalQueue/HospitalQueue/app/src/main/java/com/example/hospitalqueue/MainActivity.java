package com.example.hospitalqueue;

import android.content.Intent;
import android.os.Bundle;
import android.widget.Button;
import androidx.appcompat.app.AppCompatActivity;
import androidx.appcompat.app.AppCompatDelegate;

public class MainActivity extends AppCompatActivity {

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        AppCompatDelegate.setDefaultNightMode(AppCompatDelegate.MODE_NIGHT_NO);
        super.onCreate(savedInstanceState);
        setContentView(R.layout.activity_main);

        Button btnPatient = findViewById(R.id.btnPatient);
        Button btnStaff = findViewById(R.id.btnStaff);

        btnPatient.setOnClickListener(v ->
                startActivity(new Intent(this, PatientLoginActivity.class)));

        btnStaff.setOnClickListener(v ->
                startActivity(new Intent(this, StaffLoginActivity.class)));
    }
}