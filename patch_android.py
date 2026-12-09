import os

manifest_path = "android/app/src/main/AndroidManifest.xml"
with open(manifest_path, "r", encoding="utf-8") as f:
    content = f.read()

intent_block = """            <intent-filter>
                <action android:name="android.intent.action.SEND" />
                <category android:name="android.intent.category.DEFAULT" />
                <data android:mimeType="text/plain" />
            </intent-filter>
        </activity>"""

if "android.intent.action.SEND" not in content:
    content = content.replace("</activity>", intent_block, 1)
    with open(manifest_path, "w", encoding="utf-8") as f:
        f.write(content)

# Also patch MainActivity.java to forward shared text/URLs to WebView
for root, _, files in os.walk("android/app/src/main/java"):
    for fn in files:
        if fn == "MainActivity.java":
            ma_path = os.path.join(root, fn)
            with open(ma_path, "r", encoding="utf-8") as f:
                ma = f.read()
            pkg_line = ma.splitlines()[0]
            new_ma = pkg_line + """

import android.content.Intent;
import android.os.Bundle;
import com.getcapacitor.BridgeActivity;
import org.json.JSONObject;

public class MainActivity extends BridgeActivity {
    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        handleShareIntent(getIntent());
    }

    @Override
    protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        setIntent(intent);
        handleShareIntent(intent);
    }

    private void handleShareIntent(Intent intent) {
        if (intent != null && Intent.ACTION_SEND.equals(intent.getAction()) && "text/plain".equals(intent.getType())) {
            String sharedText = intent.getStringExtra(Intent.EXTRA_TEXT);
            String sharedTitle = intent.getStringExtra(Intent.EXTRA_SUBJECT);
            if (sharedText != null || sharedTitle != null) {
                final String t = JSONObject.quote(sharedTitle != null ? sharedTitle : "");
                final String txt = JSONObject.quote(sharedText != null ? sharedText : "");
                if (this.bridge != null && this.bridge.getWebView() != null) {
                    this.bridge.getWebView().postDelayed(() -> {
                        this.bridge.getWebView().evaluateJavascript(
                            "if(window.receiveAndroidShare){window.receiveAndroidShare(" + t + "," + txt + ");}",
                            null
                        );
                    }, 900);
                }
            }
        }
    }
}
"""
            with open(ma_path, "w", encoding="utf-8") as f:
                f.write(new_ma)
