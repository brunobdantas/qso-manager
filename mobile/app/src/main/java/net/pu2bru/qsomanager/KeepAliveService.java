package net.pu2bru.qsomanager;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.Context;
import android.content.Intent;
import android.content.pm.ServiceInfo;
import android.os.IBinder;
import android.os.PowerManager;
import android.util.Log;

/**
 * Keeps the app running while a download or a write is in progress and the
 * screen is off or another app is in front. Stops by itself when it ends.
 */
public class KeepAliveService extends Service {
    private static final String CHANNEL = "work";
    private static final long CHECK_MS = 3000;
    private volatile boolean running;
    private PowerManager.WakeLock wakeLock;

    /** Must be called while the app is still visible. */
    static void startIfBusy(Context context) {
        if (!Server.busy()) return;
        try {
            context.startForegroundService(new Intent(context, KeepAliveService.class));
        } catch (IllegalStateException error) {
            Log.w(Server.TAG, "Could not keep the app running", error);
        }
    }

    @Override
    public int onStartCommand(Intent intent, int flags, int startId) {
        NotificationManager manager = getSystemService(NotificationManager.class);
        manager.createNotificationChannel(new NotificationChannel(
                CHANNEL, getString(R.string.channel_name), NotificationManager.IMPORTANCE_LOW));
        PendingIntent open = PendingIntent.getActivity(this, 0,
                new Intent(this, MainActivity.class), PendingIntent.FLAG_IMMUTABLE);
        Notification notification = new Notification.Builder(this, CHANNEL)
                .setSmallIcon(R.drawable.ic_working)
                .setContentTitle(getString(R.string.working_title))
                .setContentText(getString(R.string.working_text))
                .setContentIntent(open)
                .setOngoing(true)
                .build();
        startForeground(1, notification, ServiceInfo.FOREGROUND_SERVICE_TYPE_DATA_SYNC);
        if (!running) {
            running = true;
            wakeLock = getSystemService(PowerManager.class)
                    .newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "QSOManager:work");
            wakeLock.acquire(60 * 60 * 1000L);
            new Thread(this::watch, "keep-alive").start();
        }
        return START_NOT_STICKY;
    }

    private void watch() {
        try {
            while (running && Server.busy()) Thread.sleep(CHECK_MS);
        } catch (InterruptedException ignored) {
            Thread.currentThread().interrupt();
        }
        stopSelf();
    }

    /** Android 15 limits this kind of service to a few hours a day. */
    @Override
    public void onTimeout(int startId, int fgsType) {
        stopSelf();
    }

    @Override
    public void onDestroy() {
        running = false;
        if (wakeLock != null && wakeLock.isHeld()) wakeLock.release();
        super.onDestroy();
    }

    @Override
    public IBinder onBind(Intent intent) {
        return null;
    }
}
