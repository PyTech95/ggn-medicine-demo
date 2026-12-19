package com.pytech.ggn;

import android.Manifest;
import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.ClipData;
import android.app.KeyguardManager;
import android.content.SharedPreferences;
import android.hardware.biometrics.BiometricPrompt;
import android.os.CancellationSignal;
import android.os.Handler;
import android.os.Looper;
import android.view.MotionEvent;
import android.webkit.JavascriptInterface;
import android.widget.Button;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.graphics.Color;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.provider.MediaStore;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.view.WindowInsets;
import android.webkit.GeolocationPermissions;
import android.webkit.PermissionRequest;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.ProgressBar;
import android.widget.TextView;

import androidx.core.content.FileProvider;

import com.android.installreferrer.api.InstallReferrerClient;
import com.android.installreferrer.api.InstallReferrerStateListener;
import com.android.installreferrer.api.ReferrerDetails;

import java.io.File;
import java.io.IOException;

/**
 * GGN demo app: a full-screen WebView over the live demo, with camera (QR scan and box photos),
 * location and file upload support. The Patient and Rider flavours only differ in START_URL,
 * name and colours.
 */
public class MainActivity extends Activity {

    private static final int REQ_FILE = 101;
    private static final int REQ_LOCATION = 102;
    private static final int REQ_CAMERA = 103;
    private static final int REQ_MEDIA = 104;
    private static final int REQ_UNLOCK = 105;

    private WebView web;
    private View loading;
    private String startUrl;
    private String host;

    private ValueCallback<Uri[]> fileCallback;
    private Uri cameraUri;
    private GeolocationPermissions.Callback geoCallback;
    private String geoOrigin;
    private PermissionRequest pendingCameraRequest;
    private PermissionRequest pendingMediaRequest;
    private String pendingRef;     // invite code from the Play Store link, passed to the web app once
    private boolean pageReady;
    // work lock for riders: face, fingerprint or the phone's PIN after some minutes away or idle
    private View lockView;
    private long awaySince;
    private long lastActive = System.currentTimeMillis();
    private boolean unlocking;
    private final Handler handler = new Handler(Looper.getMainLooper());

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        startUrl = BuildConfig.START_URL;
        host = Uri.parse(startUrl).getHost();

        FrameLayout root = new FrameLayout(this);
        root.setBackgroundColor(getColor(R.color.brand));
        web = new WebView(this);
        web.setBackgroundColor(Color.WHITE);
        root.addView(web, new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
        loading = buildLoadingView();
        root.addView(loading, new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
        setContentView(root);

        // Keep content clear of the status bar, navigation bar and keyboard on every Android version.
        if (Build.VERSION.SDK_INT >= 30) {
            getWindow().setDecorFitsSystemWindows(false);
        }
        root.setOnApplyWindowInsetsListener((v, insets) -> {
            int left, top, right, bottom;
            if (Build.VERSION.SDK_INT >= 30) {
                android.graphics.Insets i = insets.getInsets(WindowInsets.Type.systemBars() | WindowInsets.Type.ime());
                left = i.left;
                top = i.top;
                right = i.right;
                bottom = i.bottom;
            } else {
                left = insets.getSystemWindowInsetLeft();
                top = insets.getSystemWindowInsetTop();
                right = insets.getSystemWindowInsetRight();
                bottom = insets.getSystemWindowInsetBottom();
            }
            v.setPadding(left, top, right, bottom);
            return insets;
        });

        // Android 13+ back gesture (predictive back is on by default when targeting Android 16):
        // go back inside the web app first, leave the app only from its first page.
        if (Build.VERSION.SDK_INT >= 33) {
            getOnBackInvokedDispatcher().registerOnBackInvokedCallback(
                    android.window.OnBackInvokedDispatcher.PRIORITY_DEFAULT, () -> {
                        if (web != null && web.canGoBack()) {
                            web.goBack();
                        } else {
                            finish();
                        }
                    });
        }

        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setGeolocationEnabled(true);
        s.setMediaPlaybackRequiresUserGesture(false);
        s.setLoadWithOverviewMode(true);
        s.setUseWideViewPort(true);
        s.setUserAgentString(s.getUserAgentString() + " SwansetuApp/3.2 calls/1");

        web.addJavascriptInterface(new NativeBridge(), "SwansetuAndroid");
        web.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                Uri u = request.getUrl();
                String scheme = u.getScheme();
                boolean isWeb = "https".equals(scheme) || "http".equals(scheme);
                if (isWeb && sameSite(u.getHost())) {
                    return false;
                }
                try {
                    startActivity(new Intent(Intent.ACTION_VIEW, u));
                } catch (ActivityNotFoundException ignored) {
                    // nothing can open it
                }
                return true;
            }

            @Override
            public void onPageFinished(WebView view, String url) {
                loading.setVisibility(View.GONE);
                pageReady = true;
                passRef();
                if (sameSite(Uri.parse(url).getHost())) {
                    view.evaluateJavascript("window.SwansetuNative=window.SwansetuNative||{platform:'android',"
                            + "setLock:function(m){SwansetuAndroid.setLock(Number(m||0))},active:function(){SwansetuAndroid.active()}};", null);
                }
            }

            @Override
            public void onReceivedError(WebView view, WebResourceRequest request, WebResourceError error) {
                if (request.isForMainFrame()) {
                    loading.setVisibility(View.GONE);
                    view.loadDataWithBaseURL(null, offlineHtml(), "text/html", "utf-8", null);
                }
            }
        });

        web.setWebChromeClient(new WebChromeClient() {
            @Override
            public void onGeolocationPermissionsShowPrompt(String origin, GeolocationPermissions.Callback callback) {
                if (hasLocation()) {
                    callback.invoke(origin, true, false);
                } else {
                    geoOrigin = origin;
                    geoCallback = callback;
                    requestPermissions(new String[]{Manifest.permission.ACCESS_FINE_LOCATION,
                            Manifest.permission.ACCESS_COARSE_LOCATION}, REQ_LOCATION);
                }
            }

            @Override
            public void onPermissionRequest(final PermissionRequest request) {
                runOnUiThread(() -> {
                    if (!sameSite(request.getOrigin().getHost())) {
                        request.deny();
                        return;
                    }
                    java.util.List<String> need = new java.util.ArrayList<>();
                    for (String r : request.getResources()) {
                        if (PermissionRequest.RESOURCE_VIDEO_CAPTURE.equals(r) && !has(Manifest.permission.CAMERA)) {
                            need.add(Manifest.permission.CAMERA);
                        } else if (PermissionRequest.RESOURCE_AUDIO_CAPTURE.equals(r) && !has(Manifest.permission.RECORD_AUDIO)) {
                            need.add(Manifest.permission.RECORD_AUDIO);
                        }
                    }
                    if (need.isEmpty()) {
                        grantAllowed(request);
                    } else {
                        if (pendingMediaRequest != null) {
                            pendingMediaRequest.deny();
                        }
                        pendingMediaRequest = request;
                        requestPermissions(need.toArray(new String[0]), REQ_MEDIA);
                    }
                });
            }

            @Override
            public boolean onShowFileChooser(WebView view, ValueCallback<Uri[]> callback, FileChooserParams params) {
                if (fileCallback != null) {
                    fileCallback.onReceiveValue(null);
                }
                fileCallback = callback;
                cameraUri = null;

                boolean wantsImage = false;
                for (String t : params.getAcceptTypes()) {
                    if (t != null && (t.startsWith("image") || t.isEmpty())) {
                        wantsImage = true;
                    }
                }
                Intent chooser = Intent.createChooser(params.createIntent(), "Choose a photo or file");
                if (wantsImage && has(Manifest.permission.CAMERA)) {
                    Intent camera = cameraIntent();
                    if (camera != null) {
                        chooser.putExtra(Intent.EXTRA_INITIAL_INTENTS, new Intent[]{camera});
                    }
                }
                try {
                    startActivityForResult(chooser, REQ_FILE);
                } catch (ActivityNotFoundException e) {
                    fileCallback = null;
                    return false;
                }
                return true;
            }
        });

        if (savedInstanceState != null) {
            web.restoreState(savedInstanceState);
        } else {
            web.loadUrl(startUrl);
        }
        readInstallReferrer();
        if (lockMinutes() > 0) {
            showLock();   // riders on the work lock unlock to start
        }
        handler.postDelayed(idleCheck, 30000);
        // Ask once up front so QR scanning and photos work on the first try.
        if (!has(Manifest.permission.CAMERA)) {
            requestPermissions(new String[]{Manifest.permission.CAMERA}, 0);
        }
    }

    private Intent cameraIntent() {
        try {
            File dir = new File(getCacheDir(), "images");
            if (!dir.exists() && !dir.mkdirs()) {
                return null;
            }
            File file = File.createTempFile("ggn_", ".jpg", dir);
            cameraUri = FileProvider.getUriForFile(this, getPackageName() + ".fileprovider", file);
            Intent i = new Intent(MediaStore.ACTION_IMAGE_CAPTURE);
            i.putExtra(MediaStore.EXTRA_OUTPUT, cameraUri);
            i.setClipData(ClipData.newRawUri("", cameraUri));
            i.addFlags(Intent.FLAG_GRANT_WRITE_URI_PERMISSION | Intent.FLAG_GRANT_READ_URI_PERMISSION);
            return i;
        } catch (IOException | IllegalArgumentException e) {
            cameraUri = null;
            return null;
        }
    }

    @Override
    protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        if (requestCode == REQ_UNLOCK) {
            unlocking = false;
            if (resultCode == RESULT_OK) {
                hideLock();
            }
            return;
        }
        if (requestCode == REQ_FILE && fileCallback != null) {
            Uri[] result = null;
            if (resultCode == RESULT_OK) {
                if (data != null && (data.getData() != null || data.getClipData() != null)) {
                    result = WebChromeClient.FileChooserParams.parseResult(resultCode, data);
                }
                if (result == null && cameraUri != null) {
                    result = new Uri[]{cameraUri};
                }
            }
            fileCallback.onReceiveValue(result);
            fileCallback = null;
            return;
        }
        super.onActivityResult(requestCode, resultCode, data);
    }

    @Override
    public void onRequestPermissionsResult(int requestCode, String[] permissions, int[] results) {
        boolean anyGranted = false;
        for (int r : results) {
            if (r == PackageManager.PERMISSION_GRANTED) {
                anyGranted = true;
            }
        }
        if (requestCode == REQ_LOCATION && geoCallback != null) {
            geoCallback.invoke(geoOrigin, anyGranted, false);
            geoCallback = null;
        } else if (requestCode == REQ_MEDIA && pendingMediaRequest != null) {
            grantAllowed(pendingMediaRequest);
            pendingMediaRequest = null;
        } else if (requestCode == REQ_CAMERA && pendingCameraRequest != null) {
            if (anyGranted) {
                pendingCameraRequest.grant(new String[]{PermissionRequest.RESOURCE_VIDEO_CAPTURE});
            } else {
                pendingCameraRequest.deny();
            }
            pendingCameraRequest = null;
        }
    }

    // ---------------------------------------------------------------- work lock
    private int lockMinutes() {
        return getSharedPreferences("swansetu", MODE_PRIVATE).getInt("lock_minutes", 0);
    }

    /** Called from the web app: setLock(10) when a rider starts the day, setLock(0) when the day ends. */
    private final class NativeBridge {
        @JavascriptInterface
        public void setLock(int minutes) {
            int m = Math.max(0, Math.min(minutes, 240));
            getSharedPreferences("swansetu", MODE_PRIVATE).edit().putInt("lock_minutes", m).apply();
            lastActive = System.currentTimeMillis();
        }

        @JavascriptInterface
        public void active() {
            lastActive = System.currentTimeMillis();
        }
    }

    private final Runnable idleCheck = new Runnable() {
        @Override
        public void run() {
            int m = lockMinutes();
            if (m > 0 && lockView == null && System.currentTimeMillis() - lastActive >= m * 60000L) {
                showLock();
            }
            handler.postDelayed(this, 30000);
        }
    };

    @Override
    public boolean dispatchTouchEvent(MotionEvent ev) {
        lastActive = System.currentTimeMillis();
        return super.dispatchTouchEvent(ev);
    }

    @Override
    protected void onPause() {
        super.onPause();
        awaySince = System.currentTimeMillis();
    }

    @Override
    protected void onResume() {
        super.onResume();
        int m = lockMinutes();
        if (m > 0 && awaySince > 0 && System.currentTimeMillis() - awaySince >= m * 60000L) {
            showLock();
        }
        awaySince = 0;
        lastActive = System.currentTimeMillis();
    }

    private void showLock() {
        if (lockView == null) {
            LinearLayout box = new LinearLayout(this);
            box.setOrientation(LinearLayout.VERTICAL);
            box.setGravity(Gravity.CENTER);
            box.setBackgroundColor(getColor(R.color.brand));
            box.setClickable(true);   // nothing behind it can be touched
            TextView t = new TextView(this);
            t.setText("Swansetu is locked");
            t.setTextColor(Color.WHITE);
            t.setTextSize(22);
            t.setGravity(Gravity.CENTER);
            TextView sub = new TextView(this);
            sub.setText("Unlock with your face, fingerprint or phone PIN to continue your day.");
            sub.setTextColor(0xCCFFFFFF);
            sub.setTextSize(15);
            sub.setGravity(Gravity.CENTER);
            sub.setPadding(60, 24, 60, 40);
            Button b = new Button(this);
            b.setText("Unlock");
            b.setOnClickListener(v -> askUnlock());
            box.addView(t);
            box.addView(sub);
            box.addView(b);
            lockView = box;
            ((FrameLayout) web.getParent()).addView(box, new FrameLayout.LayoutParams(
                    ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
        }
        askUnlock();
    }

    private void hideLock() {
        if (lockView != null) {
            ((ViewGroup) lockView.getParent()).removeView(lockView);
            lockView = null;
        }
        lastActive = System.currentTimeMillis();
    }

    private void askUnlock() {
        if (unlocking) {
            return;
        }
        KeyguardManager km = (KeyguardManager) getSystemService(KEYGUARD_SERVICE);
        if (km == null || !km.isDeviceSecure()) {
            hideLock();   // no face, fingerprint or PIN set on this phone: nothing to check against
            return;
        }
        unlocking = true;
        if (Build.VERSION.SDK_INT >= 29) {
            BiometricPrompt.Builder pb = new BiometricPrompt.Builder(this)
                    .setTitle("Unlock Swansetu")
                    .setSubtitle("Confirm it is you");
            if (Build.VERSION.SDK_INT >= 30) {
                pb.setAllowedAuthenticators(android.hardware.biometrics.BiometricManager.Authenticators.BIOMETRIC_WEAK
                        | android.hardware.biometrics.BiometricManager.Authenticators.DEVICE_CREDENTIAL);
            } else {
                pb.setDeviceCredentialAllowed(true);
            }
            pb.build().authenticate(new CancellationSignal(), getMainExecutor(), new BiometricPrompt.AuthenticationCallback() {
                @Override
                public void onAuthenticationSucceeded(BiometricPrompt.AuthenticationResult result) {
                    unlocking = false;
                    hideLock();
                }

                @Override
                public void onAuthenticationError(int code, CharSequence msg) {
                    unlocking = false;   // stays locked; the Unlock button asks again
                }
            });
        } else {
            Intent i = km.createConfirmDeviceCredentialIntent("Unlock Swansetu", "Confirm it is you");
            if (i == null) {
                unlocking = false;
                hideLock();
            } else {
                startActivityForResult(i, REQ_UNLOCK);
            }
        }
    }

    /** Grant the camera and microphone parts the person has allowed; deny if none. */
    private void grantAllowed(PermissionRequest request) {
        java.util.List<String> ok = new java.util.ArrayList<>();
        for (String r : request.getResources()) {
            if (PermissionRequest.RESOURCE_VIDEO_CAPTURE.equals(r) && has(Manifest.permission.CAMERA)) {
                ok.add(r);
            } else if (PermissionRequest.RESOURCE_AUDIO_CAPTURE.equals(r) && has(Manifest.permission.RECORD_AUDIO)) {
                ok.add(r);
            }
        }
        if (ok.isEmpty()) {
            request.deny();
        } else {
            request.grant(ok.toArray(new String[0]));
        }
    }

    /** First start only: read the invite code from the Play Store link (referrer "ref=CODE"). */
    private void readInstallReferrer() {
        final SharedPreferences prefs = getSharedPreferences("swansetu", MODE_PRIVATE);
        if (prefs.getBoolean("ref_checked", false)) {
            return;
        }
        final InstallReferrerClient client = InstallReferrerClient.newBuilder(this).build();
        try {
            client.startConnection(new InstallReferrerStateListener() {
                @Override
                public void onInstallReferrerSetupFinished(int code) {
                    try {
                        if (code == InstallReferrerClient.InstallReferrerResponse.OK) {
                            ReferrerDetails d = client.getInstallReferrer();
                            String ref = Uri.parse("https://x/?" + d.getInstallReferrer()).getQueryParameter("ref");
                            if (ref != null && ref.matches("[A-Za-z0-9]{3,20}")) {
                                pendingRef = ref.toUpperCase();
                                runOnUiThread(MainActivity.this::passRef);
                            }
                        }
                        prefs.edit().putBoolean("ref_checked", code != InstallReferrerClient.InstallReferrerResponse.SERVICE_UNAVAILABLE).apply();
                    } catch (Exception ignored) {
                        // no referrer: nothing to pass
                    } finally {
                        client.endConnection();
                    }
                }

                @Override
                public void onInstallReferrerServiceDisconnected() {
                    // try again on the next start
                }
            });
        } catch (Exception ignored) {
            // Play services missing: nothing to read
        }
    }

    /** The web app keeps the code and fills it in on the sign-up screen. */
    private void passRef() {
        if (pendingRef == null || !pageReady || web == null) {
            return;
        }
        web.evaluateJavascript("try{localStorage.setItem('ggn_ref','" + pendingRef + "');"
                + "var f=document.getElementById('psr');if(f&&!f.value)f.value='" + pendingRef + "'}catch(e){}", null);
        pendingRef = null;
    }

    private boolean has(String permission) {
        return checkSelfPermission(permission) == PackageManager.PERMISSION_GRANTED;
    }

    private boolean hasLocation() {
        return has(Manifest.permission.ACCESS_FINE_LOCATION) || has(Manifest.permission.ACCESS_COARSE_LOCATION);
    }

    private View buildLoadingView() {
        LinearLayout box = new LinearLayout(this);
        box.setOrientation(LinearLayout.VERTICAL);
        box.setGravity(Gravity.CENTER);
        box.setBackgroundColor(getColor(R.color.brand));
        ProgressBar bar = new ProgressBar(this);
        bar.setIndeterminateTintList(android.content.res.ColorStateList.valueOf(Color.WHITE));
        box.addView(bar);
        TextView title = new TextView(this);
        title.setText(R.string.loading);
        title.setTextColor(Color.WHITE);
        title.setTextSize(18);
        title.setGravity(Gravity.CENTER);
        title.setPadding(40, 36, 40, 8);
        box.addView(title);
        TextView sub = new TextView(this);
        sub.setText("The first start after a quiet period can take up to a minute.");
        sub.setTextColor(0xCCFFFFFF);
        sub.setTextSize(13);
        sub.setGravity(Gravity.CENTER);
        sub.setPadding(60, 0, 60, 0);
        box.addView(sub);
        return box;
    }

    private String offlineHtml() {
        return "<html><head><meta name='viewport' content='width=device-width,initial-scale=1'></head>"
                + "<body style='font-family:sans-serif;text-align:center;padding:60px 24px;color:#1C2430'>"
                + "<h2 style='color:#0E5E6F'>No connection</h2>"
                + "<p>GGN could not reach the server. Check your internet and try again.</p>"
                + "<p><a href='" + startUrl + "' style='display:inline-block;background:#0E5E6F;color:#fff;"
                + "padding:12px 22px;border-radius:10px;text-decoration:none'>Try again</a></p></body></html>";
    }

    @Override
    protected void onSaveInstanceState(Bundle outState) {
        super.onSaveInstanceState(outState);
        web.saveState(outState);
    }

    /** The app's own site, with or without "www." (e.g. swansetu.in and www.swansetu.in). */
    private boolean sameSite(String h) {
        if (h == null || host == null) {
            return false;
        }
        String a = h.startsWith("www.") ? h.substring(4) : h;
        String b = host.startsWith("www.") ? host.substring(4) : host;
        return a.equalsIgnoreCase(b);
    }

    @Override
    public void onBackPressed() {
        if (web != null && web.canGoBack()) {
            web.goBack();
        } else {
            super.onBackPressed();
        }
    }
}
