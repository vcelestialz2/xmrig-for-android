package ar.lumbre;

import android.app.Activity;
import android.os.*;
import android.view.WindowManager;
import android.webkit.*;
import com.chaquo.python.*;
import com.chaquo.python.android.AndroidPlatform;

public class MainActivity extends Activity {
    private PyObject engine;
    private WebView web;
    private String binary;
    private boolean visible;
    private final Handler handler = new Handler(Looper.getMainLooper());
    private final Runnable guard = new Runnable() {
        public void run() {
            if (hot()) request("hot", "");
            handler.postDelayed(this, 3000);
        }
    };

    private boolean hot() {
        return Build.VERSION.SDK_INT >= 29 &&
            getSystemService(PowerManager.class).getCurrentThermalStatus() >= PowerManager.THERMAL_STATUS_SEVERE;
    }

    @JavascriptInterface public synchronized String request(String action, String wallet) {
        if ("start".equals(action) && !visible) action = "stop";
        if ("start".equals(action) && hot())
            return "{\"message\":\"Temperatura alta. Esperá a que se enfríe.\",\"active\":false,\"speed\":null,\"accepted\":0,\"rejected\":0,\"seconds\":0}";
        String result = engine.callAttr("request", action, binary, wallet).toString();
        boolean running = result.contains("\"active\": true");
        runOnUiThread(() -> {
            if (running && visible) getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
            else getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        });
        return result;
    }
    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        if (!Python.isStarted()) Python.start(new AndroidPlatform(this));
        engine = Python.getInstance().getModule("minero");
        binary = getApplicationInfo().nativeLibraryDir + "/libxmrig.so";
        web = new WebView(this);
        web.setBackgroundColor(0xff101318);
        web.getSettings().setJavaScriptEnabled(true);
        web.getSettings().setAllowContentAccess(false);
        web.getSettings().setAllowFileAccess(false);
        web.getSettings().setBlockNetworkLoads(true);
        web.setWebViewClient(new WebViewClient() {
            @Override public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest req) { return true; }
            @Override public boolean onRenderProcessGone(WebView view, RenderProcessGoneDetail detail) {
                request("stop", "");
                finish();
                return true;
            }
        });
        web.addJavascriptInterface(this,"Android");
        web.setFitsSystemWindows(true);
        setContentView(web);
        web.loadUrl("file:///android_asset/index.html");
    }
    @Override protected synchronized void onResume() {
        super.onResume();
        visible = true;
        handler.post(guard);
    }
    @Override protected synchronized void onPause() {
        visible = false;
        handler.removeCallbacks(guard);
        request("stop", "");
        super.onPause();
    }
    @Override protected void onDestroy() {
        web.removeJavascriptInterface("Android");
        if (web.getParent() instanceof android.view.ViewGroup)
            ((android.view.ViewGroup) web.getParent()).removeView(web);
        web.destroy();
        super.onDestroy();
    }
}
