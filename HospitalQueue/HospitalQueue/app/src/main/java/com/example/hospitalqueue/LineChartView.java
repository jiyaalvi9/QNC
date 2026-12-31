package com.example.hospitalqueue;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.Path;
import android.view.View;

public class LineChartView extends View {
    private final int[] data;
    private final Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);

    public LineChartView(Context context, int[] data) {
        super(context);
        this.data = data;
        float density = context.getResources().getDisplayMetrics().density;
        paint.setColor(0xFF0B5C56);
        paint.setStyle(Paint.Style.STROKE);
        paint.setStrokeWidth(3 * density);
        paint.setStrokeCap(Paint.Cap.ROUND);
        paint.setStrokeJoin(Paint.Join.ROUND);
        setContentDescription(context.getString(R.string.chart_title));
    }

    @Override
    protected void onDraw(Canvas canvas) {
        super.onDraw(canvas);
        if (data.length < 2) return;

        int max = 1;
        for (int value : data) max = Math.max(max, value);

        float pad = paint.getStrokeWidth();
        float w = getWidth() - 2 * pad;
        float h = getHeight() - 2 * pad;

        Path path = new Path();
        for (int i = 0; i < data.length; i++) {
            float x = pad + i * w / (data.length - 1);
            float y = pad + h - data[i] * h / max;
            if (i == 0) path.moveTo(x, y); else path.lineTo(x, y);
        }
        canvas.drawPath(path, paint);
    }
}
