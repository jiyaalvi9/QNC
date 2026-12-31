package com.example.hospitalqueue;
import android.content.Context;
import android.content.SharedPreferences;
import android.util.Base64;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.SecureRandom;

public class UserStore {
    private static final String STAFF_KEY = "CITY-2026";

    private static SharedPreferences prefs(Context context) {
        SharedPreferences p = context.getApplicationContext()
                .getSharedPreferences("users", Context.MODE_PRIVATE);

        if (!p.contains("seeded")) {
            save(p, "staff@hospital.com", "staff1234", "staff");
            save(p, "patient@hospital.com", "patient1234", "patient");

            p.edit().putBoolean("seeded", true).apply();
        }

        return p;
    }

    private static void save(SharedPreferences p, String email, String password, String role) {
        byte[] saltBytes = new byte[16];
        new SecureRandom().nextBytes(saltBytes);
        String salt = Base64.encodeToString(saltBytes, Base64.NO_WRAP);
        p.edit().putString("user_" + email, role + "|" + salt + "|" + hash(salt, password)).apply();
    }

    private static String hash(String salt, String password) {
        try {
            MessageDigest digest = MessageDigest.getInstance("SHA-256");
            byte[] bytes = digest.digest((salt + password).getBytes(StandardCharsets.UTF_8));
            return Base64.encodeToString(bytes, Base64.NO_WRAP);
        } catch (Exception e) {
            throw new RuntimeException(e);
        }
    }

    // Returns 0 on success, otherwise the id of an error message
    public static int registerPatient(Context context, String email, String password) {
        String cleanEmail = email.trim().toLowerCase();
        if (!cleanEmail.contains("@")) return R.string.err_email;
        if (password.length() < 6) return R.string.err_password_short;
        SharedPreferences p = prefs(context);
        if (p.contains("user_" + cleanEmail)) return R.string.err_taken;
        save(p, cleanEmail, password, "patient");
        return 0;
    }

    public static boolean checkLogin(Context context, String email, String password, String role) {
        String saved = prefs(context).getString("user_" + email.trim().toLowerCase(), null);
        if (saved == null) return false;
        String[] parts = saved.split("\\|");
        return parts[0].equals(role) && parts[2].equals(hash(parts[1], password));
    }

    public static boolean staffKeyOk(String key) {
        return STAFF_KEY.equals(key);
    }
}