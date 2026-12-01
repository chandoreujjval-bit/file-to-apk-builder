package com.builder.generated
import android.app.Activity
import android.os.Bundle
import android.webkit.WebView
import android.webkit.WebViewClient

class MainActivity : Activity() {
 override fun onCreate(savedInstanceState: Bundle?) {
  super.onCreate(savedInstanceState)
  val web = WebView(this)
  web.settings.javaScriptEnabled = false
  web.settings.allowFileAccess = true
  web.webViewClient = WebViewClient()
  setContentView(web)
  web.loadUrl("file:///android_asset/index.html")
 }
}
