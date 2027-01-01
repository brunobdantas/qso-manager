package net.pu2bru.qsomanager;

import android.annotation.SuppressLint;
import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.ClipData;
import android.content.Intent;
import android.content.pm.ApplicationInfo;
import android.graphics.Color;
import android.net.Uri;
import android.os.Bundle;
import android.text.Html;
import android.util.Log;
import android.view.View;
import android.view.WindowInsets;
import android.view.WindowInsetsController;
import android.webkit.CookieManager;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.FrameLayout;

import java.lang.ref.WeakReference;

/** Shows the desktop interface, served by the server inside the app. */
public class MainActivity extends Activity {
    private static final int PICK_FILE = 1;
    // Closes an open window first; only then does Back leave the page.
    private static final String CLOSE_DIALOG =
            "(function(){var s='[role=dialog],[aria-modal=true]',a=document.activeElement,l=document.querySelectorAll(s);"
            + "if(!l.length)return false;var d=a&&a.closest(s)?a:l[l.length-1];"
            + "d.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true}));return true})()";
    private static WeakReference<MainActivity> current = new WeakReference<>(null);

    private FrameLayout root;
    private WebView web;
    private String home;
    private ValueCallback<Uri[]> fileCallback;

    @SuppressLint("SetJavaScriptEnabled")
    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        current = new WeakReference<>(this);
        root = new FrameLayout(this);
        web = new WebView(this);
        root.addView(web);
        setContentView(root);
        applyBars("#111827", false);
        root.setOnApplyWindowInsetsListener((view, insets) -> {
            if (android.os.Build.VERSION.SDK_INT >= 30) {
                android.graphics.Insets bars = insets.getInsets(WindowInsets.Type.systemBars()
                        | WindowInsets.Type.displayCutout() | WindowInsets.Type.ime());
                view.setPadding(bars.left, bars.top, bars.right, bars.bottom);
                return WindowInsets.CONSUMED;
            }
            return view.onApplyWindowInsets(insets);
        });
        boolean debug = (getApplicationInfo().flags & ApplicationInfo.FLAG_DEBUGGABLE) != 0;
        WebView.setWebContentsDebuggingEnabled(debug);
        WebSettings settings = web.getSettings();
        settings.setJavaScriptEnabled(true);
        settings.setDomStorageEnabled(true);
        settings.setAllowFileAccess(false);
        settings.setAllowContentAccess(false);
        settings.setUserAgentString(settings.getUserAgentString() + " QSOManagerAndroid");
        web.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                Uri target = request.getUrl();
                if (home != null && target.toString().startsWith(home + "/")) return false;
                if (!"https".equals(target.getScheme()) && !"http".equals(target.getScheme())) return true;
                try {
                    startActivity(new Intent(Intent.ACTION_VIEW, target));
                } catch (ActivityNotFoundException error) {
                    Log.w(Server.TAG, "No browser for a link", error);
                }
                return true;
            }
        });
        web.setWebChromeClient(new WebChromeClient() {
            @Override
            public boolean onShowFileChooser(WebView view, ValueCallback<Uri[]> callback, FileChooserParams params) {
                if (fileCallback != null) fileCallback.onReceiveValue(null);
                fileCallback = callback;
                // Any type: Android does not know .adi files.
                Intent intent = new Intent(Intent.ACTION_OPEN_DOCUMENT)
                        .addCategory(Intent.CATEGORY_OPENABLE)
                        .setType("*/*")
                        .putExtra(Intent.EXTRA_ALLOW_MULTIPLE,
                                params.getMode() == FileChooserParams.MODE_OPEN_MULTIPLE);
                try {
                    startActivityForResult(intent, PICK_FILE);
                } catch (ActivityNotFoundException error) {
                    fileCallback = null;
                    return false;
                }
                return true;
            }
        });
        showMessage("Preparando o QSO Manager…", "Na primeira abertura, pode levar alguns segundos a mais.");
        new Thread(this::boot, "server-start").start();
    }

    private void boot() {
        try {
            String address = Server.start(getApplicationContext());
            runOnUiThread(() -> {
                if (isDestroyed()) return;
                home = address;
                CookieManager cookies = CookieManager.getInstance();
                cookies.setAcceptCookie(true);
                cookies.setCookie(address, Server.cookie(), ok -> {
                    web.loadUrl(address + "/");
                    web.postDelayed(web::clearHistory, 1500);
                });
            });
        } catch (Exception error) {
            Log.e(Server.TAG, "Server did not start", error);
            runOnUiThread(() -> showMessage("Não foi possível iniciar o QSO Manager.", String.valueOf(error.getMessage())));
        }
    }

    private void showMessage(String title, String detail) {
        String page = "<meta name=viewport content='width=device-width'><style>body{background:#111827;color:#e5e7eb;"
                + "font-family:sans-serif;display:grid;place-content:center;text-align:center;min-height:90vh;padding:0 24px}"
                + "p{color:#9ca3af;word-break:break-word}</style><h2>" + Html.escapeHtml(title) + "</h2><p>"
                + Html.escapeHtml(detail) + "</p>";
        web.loadDataWithBaseURL(null, page, "text/html", "utf-8", null);
    }

    static void setBars(String color, boolean light) {
        MainActivity activity = current.get();
        if (activity != null) activity.runOnUiThread(() -> activity.applyBars(color, light));
    }

    private void applyBars(String color, boolean light) {
        root.setBackgroundColor(Color.parseColor(color));
        if (android.os.Build.VERSION.SDK_INT < 35) {
            getWindow().setStatusBarColor(Color.parseColor(color));
            getWindow().setNavigationBarColor(Color.parseColor(color));
        }
        if (android.os.Build.VERSION.SDK_INT >= 30) {
            int both = WindowInsetsController.APPEARANCE_LIGHT_STATUS_BARS
                    | WindowInsetsController.APPEARANCE_LIGHT_NAVIGATION_BARS;
            getWindow().getInsetsController().setSystemBarsAppearance(light ? both : 0, both);
        } else {
            getWindow().getDecorView().setSystemUiVisibility(light
                    ? View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR | View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR : 0);
        }
    }

    @Override
    protected void onActivityResult(int request, int result, Intent data) {
        super.onActivityResult(request, result, data);
        if (request != PICK_FILE || fileCallback == null) return;
        Uri[] files = null;
        if (result == RESULT_OK && data != null) {
            ClipData clip = data.getClipData();
            if (clip != null) {
                files = new Uri[clip.getItemCount()];
                for (int i = 0; i < files.length; i++) files[i] = clip.getItemAt(i).getUri();
            } else if (data.getData() != null) {
                files = new Uri[] {data.getData()};
            }
        }
        fileCallback.onReceiveValue(files);
        fileCallback = null;
    }

    @Override
    protected void onPause() {
        KeepAliveService.startIfBusy(getApplicationContext());
        super.onPause();
    }

    @SuppressWarnings("deprecation")
    @Override
    public void onBackPressed() {
        web.evaluateJavascript(CLOSE_DIALOG, closed -> {
            if ("true".equals(closed)) return;
            if (web.canGoBack()) web.goBack();
            else moveTaskToBack(true);
        });
    }

    @Override
    protected void onDestroy() {
        if (fileCallback != null) fileCallback.onReceiveValue(null);
        root.removeView(web);
        web.destroy();
        super.onDestroy();
    }
}
