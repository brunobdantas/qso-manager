package net.pu2bru.qsomanager;

import android.content.ContentResolver;
import android.content.ContentValues;
import android.content.Context;
import android.net.Uri;
import android.os.Environment;
import android.provider.MediaStore;
import android.security.keystore.KeyGenParameterSpec;
import android.security.keystore.KeyProperties;

import java.io.File;
import java.io.FileInputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.security.KeyStore;
import java.util.Arrays;

import javax.crypto.Cipher;
import javax.crypto.KeyGenerator;
import javax.crypto.SecretKey;
import javax.crypto.spec.GCMParameterSpec;
import javax.crypto.spec.SecretKeySpec;

/** What the Python server asks of the phone: cipher, key storage, Downloads. */
public final class Phone {
    private static final String KEY_ALIAS = "qso-manager-credentials";
    private static final String FOLDER = "QSO Manager";
    private static Context context;

    private Phone() {}

    static void init(Context appContext) {
        context = appContext;
    }

    public static byte[] encrypt(byte[] key, byte[] nonce, byte[] data, byte[] aad) throws Exception {
        return gcm(Cipher.ENCRYPT_MODE, new SecretKeySpec(key, "AES"), nonce, data, aad);
    }

    public static byte[] decrypt(byte[] key, byte[] nonce, byte[] data, byte[] aad) throws Exception {
        return gcm(Cipher.DECRYPT_MODE, new SecretKeySpec(key, "AES"), nonce, data, aad);
    }

    private static byte[] gcm(int mode, SecretKey key, byte[] nonce, byte[] data, byte[] aad) throws Exception {
        Cipher cipher = Cipher.getInstance("AES/GCM/NoPadding");
        cipher.init(mode, key, new GCMParameterSpec(128, nonce));
        if (aad != null) cipher.updateAAD(aad);
        return cipher.doFinal(data);
    }

    /** Locks the credential key with a key that never leaves the phone's Keystore. */
    public static byte[] protect(byte[] data) throws Exception {
        Cipher cipher = Cipher.getInstance("AES/GCM/NoPadding");
        cipher.init(Cipher.ENCRYPT_MODE, phoneKey());
        byte[] nonce = cipher.getIV();
        byte[] sealed = cipher.doFinal(data);
        byte[] out = Arrays.copyOf(nonce, nonce.length + sealed.length);
        System.arraycopy(sealed, 0, out, nonce.length, sealed.length);
        return out;
    }

    public static byte[] unprotect(byte[] data) throws Exception {
        return gcm(Cipher.DECRYPT_MODE, phoneKey(),
                Arrays.copyOf(data, 12), Arrays.copyOfRange(data, 12, data.length), null);
    }

    private static synchronized SecretKey phoneKey() throws Exception {
        KeyStore store = KeyStore.getInstance("AndroidKeyStore");
        store.load(null);
        SecretKey key = (SecretKey) store.getKey(KEY_ALIAS, null);
        if (key != null) return key;
        KeyGenerator generator =
                KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, "AndroidKeyStore");
        generator.init(new KeyGenParameterSpec.Builder(KEY_ALIAS,
                KeyProperties.PURPOSE_ENCRYPT | KeyProperties.PURPOSE_DECRYPT)
                .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
                .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
                .setKeySize(256)
                .build());
        return generator.generateKey();
    }

    /** Copies a finished file to Downloads/QSO Manager; returns the name it got. */
    public static String saveToDownloads(String path, String name) throws IOException {
        ContentResolver resolver = context.getContentResolver();
        ContentValues values = new ContentValues();
        values.put(MediaStore.Downloads.DISPLAY_NAME, name);
        // A generic type keeps Android from adding an extension to .adi files.
        values.put(MediaStore.Downloads.MIME_TYPE, "application/octet-stream");
        values.put(MediaStore.Downloads.RELATIVE_PATH, Environment.DIRECTORY_DOWNLOADS + "/" + FOLDER);
        values.put(MediaStore.Downloads.IS_PENDING, 1);
        Uri uri = resolver.insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI, values);
        if (uri == null) throw new IOException("O Android não criou o arquivo em Downloads");
        try {
            try (InputStream in = new FileInputStream(new File(path));
                    OutputStream out = resolver.openOutputStream(uri)) {
                byte[] buffer = new byte[1 << 16];
                int read;
                while ((read = in.read(buffer)) > 0) out.write(buffer, 0, read);
            }
            ContentValues done = new ContentValues();
            done.put(MediaStore.Downloads.IS_PENDING, 0);
            resolver.update(uri, done, null, null);
        } catch (IOException | RuntimeException error) {
            resolver.delete(uri, null, null);
            throw error;
        }
        return name;
    }

    /** Matches the status and navigation bars to the theme chosen in the app. */
    public static void setBars(String color, boolean light) {
        MainActivity.setBars(color, light);
    }
}
