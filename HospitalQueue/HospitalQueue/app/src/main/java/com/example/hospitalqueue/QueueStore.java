package com.example.hospitalqueue;

import android.content.Context;
import android.content.SharedPreferences;
import android.text.TextUtils;
import java.util.ArrayList;

// All queue data lives here. Areas: 0 = Emergency, 1 = OPD, 2 = Pharmacy.
public class QueueStore {
    private static final int AREAS = 3;
    private static final int[] LIMIT = {15, 25, 20};
    private static final float[] MINUTES_EACH = {1.25f, 0.9f, 0.8f};

    private static SharedPreferences prefs;
    private static int emergencyCount;
    private static final int[] lastToken = new int[AREAS];
    private static final int[] serving = new int[AREAS];
    private static final int[] myToken = new int[AREAS];
    private static final ArrayList<ArrayList<Integer>> waiting = new ArrayList<>();
    private static final ArrayList<ArrayList<Integer>> early = new ArrayList<>();
    private static final ArrayList<ArrayList<Long>> taken = new ArrayList<>();   // when tokens were taken
    private static final ArrayList<long[]> outOfTurn = new ArrayList<>();        // {area, token, serving, time}

    public static void init(Context context) {
        if (prefs != null) return;
        prefs = context.getApplicationContext().getSharedPreferences("queue", Context.MODE_PRIVATE);
        for (int a = 0; a < AREAS; a++) {
            waiting.add(new ArrayList<>());
            early.add(new ArrayList<>());
            taken.add(new ArrayList<>());
        }
        if (prefs.getBoolean("seeded", false)) {
            load();
        } else {
            seed();
            save();
        }
    }

    // Starting sample data, used the first time the app opens
    private static void seed() {
        emergencyCount = 21;
        serving[1] = 24;
        lastToken[1] = 41;
        for (int n = 25; n <= 41; n++) waiting.get(1).add(n);
        serving[2] = 11;
        lastToken[2] = 20;
        for (int n = 12; n <= 20; n++) waiting.get(2).add(n);
    }

    private static void save() {
        SharedPreferences.Editor e = prefs.edit();
        e.putBoolean("seeded", true);
        e.putInt("emergency", emergencyCount);
        for (int a = 0; a < AREAS; a++) {
            e.putInt("last" + a, lastToken[a]);
            e.putInt("serving" + a, serving[a]);
            e.putInt("my" + a, myToken[a]);
            e.putString("waiting" + a, TextUtils.join(",", waiting.get(a)));
            e.putString("early" + a, TextUtils.join(",", early.get(a)));
            e.putString("taken" + a, TextUtils.join(",", taken.get(a)));
        }
        StringBuilder sb = new StringBuilder();
        for (long[] alert : outOfTurn) {
            if (sb.length() > 0) sb.append(";");
            sb.append(alert[0]).append(",").append(alert[1]).append(",")
                    .append(alert[2]).append(",").append(alert[3]);
        }
        e.putString("outOfTurn", sb.toString());
        e.apply();
    }

    private static void load() {
        emergencyCount = prefs.getInt("emergency", 0);
        for (int a = 0; a < AREAS; a++) {
            lastToken[a] = prefs.getInt("last" + a, 0);
            serving[a] = prefs.getInt("serving" + a, 0);
            myToken[a] = prefs.getInt("my" + a, 0);
            fillInts(waiting.get(a), prefs.getString("waiting" + a, ""));
            fillInts(early.get(a), prefs.getString("early" + a, ""));
            fillLongs(taken.get(a), prefs.getString("taken" + a, ""));
        }
        outOfTurn.clear();
        String text = prefs.getString("outOfTurn", "");
        if (!text.isEmpty()) {
            for (String item : text.split(";")) {
                String[] p = item.split(",");
                outOfTurn.add(new long[]{Long.parseLong(p[0]), Long.parseLong(p[1]),
                        Long.parseLong(p[2]), Long.parseLong(p[3])});
            }
        }
    }

    private static void fillInts(ArrayList<Integer> list, String text) {
        list.clear();
        if (text.isEmpty()) return;
        for (String part : text.split(",")) list.add(Integer.parseInt(part));
    }

    private static void fillLongs(ArrayList<Long> list, String text) {
        list.clear();
        if (text.isEmpty()) return;
        for (String part : text.split(",")) list.add(Long.parseLong(part));
    }

    // ----- Reading -----
    public static int getPeople(int area) {
        return area == 0 ? emergencyCount : waiting.get(area).size();
    }

    public static int getWait(int area) {
        return Math.round(getPeople(area) * MINUTES_EACH[area]);
    }

    public static int getLimit(int area) {
        return LIMIT[area];
    }

    public static int getServing(int area) {
        return serving[area];
    }

    public static ArrayList<Integer> getWaiting(int area) {
        return new ArrayList<>(waiting.get(area));
    }

    public static boolean isEarly(int area, int token) {
        return early.get(area).contains(token);
    }

    public static int getAhead(int area, int token) {
        int count = 0;
        for (int n : waiting.get(area)) {
            if (n < token) count++;
        }
        return count;
    }

    // How many tokens were taken in the last 10 minutes
    public static int getRecentArrivals(int area) {
        long cutoff = System.currentTimeMillis() - 10 * 60 * 1000;
        int count = 0;
        for (long time : taken.get(area)) {
            if (time > cutoff) count++;
        }
        return count;
    }

    public static ArrayList<long[]> getOutOfTurnAlerts() {
        return new ArrayList<>(outOfTurn);
    }

    // ----- Changing -----
    public static int takeToken(int area) {
        lastToken[area]++;
        waiting.get(area).add(lastToken[area]);
        long now = System.currentTimeMillis();
        taken.get(area).add(now);
        taken.get(area).removeIf(time -> time < now - 60 * 60 * 1000);
        save();
        return lastToken[area];
    }

    public static void callNext(int area) {
        if (waiting.get(area).isEmpty()) return;
        int next = waiting.get(area).remove(0);
        serving[area] = next;
        early.get(area).remove(Integer.valueOf(next));
        outOfTurn.removeIf(alert -> alert[0] == area && alert[1] == next);
        save();
    }

    public static void setEmergencyCount(int count) {
        emergencyCount = count;
        save();
    }

    // ----- Patient side -----
    public static void takeMyToken(int area) {
        int token = takeToken(area);
        myToken[area] = token;
        save();
    }

    // Returns 0 when the patient has no active token
    public static int getMyToken(int area) {
        int token = myToken[area];
        if (token != 0 && token != serving[area] && !waiting.get(area).contains(token)) {
            myToken[area] = 0;   // token already finished
            save();
            return 0;
        }
        return token;
    }

    // Returns true if it is the patient's turn. Otherwise, the token is marked early
    // and an out-of-turn alert is created for staff.
    public static boolean checkIn(int area, int token) {
        if (token == serving[area]) return true;
        if (!early.get(area).contains(token)) {
            early.get(area).add(token);
            outOfTurn.add(new long[]{area, token, serving[area], System.currentTimeMillis()});
        }
        save();
        return false;
    }

    public static void dismissOutOfTurn(int index) {
        if (index >= 0 && index < outOfTurn.size()) {
            outOfTurn.remove(index);
            save();
        }
    }
}