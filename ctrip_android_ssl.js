Java.perform(function () {
    console.log(">>> 携程 SSL Pinning Bypass Loading...");

    // OkHttp3
    try {
        var CertificatePinner = Java.use("okhttp3.CertificatePinner");
        CertificatePinner.check.overload('java.lang.String', 'java.util.List').implementation = function () {
            console.log("[Bypass] OkHttp3 CertificatePinner");
            return;
        };
    } catch (e) {}

    // X509TrustManager
    try {
        var X509TM = Java.use("javax.net.ssl.X509TrustManager");
        X509TM.checkServerTrusted.implementation = function () {
            console.log("[Bypass] X509TrustManager.checkServerTrusted");
            return;
        };
    } catch (e) {}

    // TrustManagerImpl (Android >=7)
    try {
        var TMI = Java.use("com.android.org.conscrypt.TrustManagerImpl");
        TMI.verifyChain.implementation = function (chain, authType, session, params, hostname) {
            console.log("[Bypass] TrustManagerImpl.verifyChain");
            return chain;
        };
    } catch (e) {}

    console.log(">>> 携程 Android SSL Pinning 已完全禁用 <<<");
});