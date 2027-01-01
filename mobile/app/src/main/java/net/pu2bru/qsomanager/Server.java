package net.pu2bru.qsomanager;

import android.content.Context;
import android.util.Log;

import com.chaquo.python.PyObject;
import com.chaquo.python.Python;
import com.chaquo.python.android.AndroidPlatform;

import java.io.BufferedReader;
import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.io.OutputStream;
import java.security.SecureRandom;
import java.util.zip.ZipEntry;
import java.util.zip.ZipInputStream;

/** The desktop backend, running inside the app and reachable only by it. */
final class Server {
    static final String TAG = "QSOManager";
    private static String url;
    private static String token;
    private static PyObject module;

    private Server() {}

    /** Starts the server once per process and returns its address. Slow: not for the UI thread. */
    static synchronized String start(Context app) throws IOException {
        if (url != null) return url;
        Phone.init(app);
        File code = unpack(app);
        if (!Python.isStarted()) Python.start(new AndroidPlatform(app));
        Python python = Python.getInstance();
        python.getModule("sys").get("path").callAttr("insert", 0, new File(code, "mobile/python").getPath());
        byte[] random = new byte[32];
        new SecureRandom().nextBytes(random);
        StringBuilder hex = new StringBuilder();
        for (byte b : random) hex.append(String.format("%02x", b));
        token = hex.toString();
        PyObject server = python.getModule("server");
        int port = server.callAttr("start", code.getPath(), app.getFilesDir().getPath(), token).toInt();
        module = server;
        url = "http://127.0.0.1:" + port;
        Log.i(TAG, "Server ready");
        return url;
    }

    static String cookie() {
        return "qso_session=" + token + "; Path=/; HttpOnly; SameSite=Strict";
    }

    /** True while a download or a write to a logbook is running. */
    static boolean busy() {
        PyObject server = module;
        return server != null && server.callAttr("busy").toBoolean();
    }

    private static File unpack(Context app) throws IOException {
        String id;
        try (BufferedReader reader = new BufferedReader(new InputStreamReader(app.getAssets().open("server.id")))) {
            id = reader.readLine().trim();
        }
        File root = new File(app.getNoBackupFilesDir(), "server");
        File target = new File(root, id);
        if (target.isDirectory()) return target;
        delete(root);
        File partial = new File(root, "partial");
        String base = partial.getCanonicalPath() + File.separator;
        try (ZipInputStream zip = new ZipInputStream(app.getAssets().open("server.zip"))) {
            byte[] buffer = new byte[1 << 16];
            ZipEntry entry;
            while ((entry = zip.getNextEntry()) != null) {
                File file = new File(partial, entry.getName());
                if (!file.getCanonicalPath().startsWith(base)) throw new IOException("Invalid bundle entry");
                if (entry.isDirectory()) continue;
                File parent = file.getParentFile();
                if (!parent.isDirectory() && !parent.mkdirs()) throw new IOException("Sem espaço para preparar o aplicativo");
                try (OutputStream out = new FileOutputStream(file)) {
                    int read;
                    while ((read = zip.read(buffer)) > 0) out.write(buffer, 0, read);
                }
            }
        }
        if (!partial.renameTo(target)) throw new IOException("Não foi possível preparar o aplicativo");
        return target;
    }

    private static void delete(File file) {
        File[] children = file.listFiles();
        if (children != null) for (File child : children) delete(child);
        file.delete();
    }
}
