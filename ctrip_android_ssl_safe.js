// 携程 SSL Pinning Bypass - 安全版本（避免崩溃）
// 使用延迟和条件检查，减少被检测的可能性

setTimeout(function() {
    Java.perform(function () {
        console.log(">>> 携程 SSL Pinning Bypass (Safe Mode) 启动中...");

        // 1. 绕过 SSL Pinning - OkHttp3
        try {
            var CertificatePinner = Java.use("okhttp3.CertificatePinner");
            CertificatePinner.check.overload('java.lang.String', 'java.util.List').implementation = function (hostname, peerCertificates) {
                console.log("[Bypass] OkHttp3 CertificatePinner.check: " + hostname);
                // 不抛出异常，直接返回
                return;
            };
            console.log("[+] OkHttp3 SSL Pinning 已禁用");
        } catch (e) {
            console.log("[-] OkHttp3 not found: " + e);
        }

        // 2. 绕过 X509TrustManager
        try {
            var X509TrustManager = Java.use("javax.net.ssl.X509TrustManager");
            var ArrayList = Java.use("java.util.ArrayList");
            
            X509TrustManager.checkServerTrusted.overload('[Ljava.security.cert.X509Certificate;', 'java.lang.String').implementation = function (chain, authType) {
                console.log("[Bypass] X509TrustManager.checkServerTrusted");
                // 直接通过验证
                return;
            };
            
            X509TrustManager.checkClientTrusted.overload('[Ljava.security.cert.X509Certificate;', 'java.lang.String').implementation = function (chain, authType) {
                console.log("[Bypass] X509TrustManager.checkClientTrusted");
                return;
            };
            
            console.log("[+] X509TrustManager 已绕过");
        } catch (e) {
            console.log("[-] X509TrustManager bypass failed: " + e);
        }

        // 3. 绕过 TrustManagerImpl (Android 7.0+)
        try {
            var TrustManagerImpl = Java.use("com.android.org.conscrypt.TrustManagerImpl");
            
            TrustManagerImpl.verifyChain.implementation = function (untrustedChain, trustAnchorChain, host, clientAuth, ocspData, tlsSctData) {
                console.log("[Bypass] TrustManagerImpl.verifyChain: " + host);
                // 返回原始链
                return untrustedChain;
            };
            
            console.log("[+] TrustManagerImpl 已绕过");
        } catch (e) {
            console.log("[-] TrustManagerImpl bypass failed: " + e);
        }

        // 4. 绕过 SSLContext
        try {
            var SSLContext = Java.use("javax.net.ssl.SSLContext");
            SSLContext.init.overload('[Ljavax.net.ssl.KeyManager;', '[Ljavax.net.ssl.TrustManager;', 'java.security.SecureRandom').implementation = function (keyManager, trustManager, secureRandom) {
                console.log("[Bypass] SSLContext.init");
                // 调用原始方法但不做验证
                this.init(keyManager, trustManager, secureRandom);
            };
            console.log("[+] SSLContext 已绕过");
        } catch (e) {
            console.log("[-] SSLContext bypass failed: " + e);
        }

        console.log(">>> 携程 SSL Pinning Bypass 完成");
        console.log(">>> 现在可以使用 Charles 抓包了");
    });
}, 1000); // 延迟 1 秒注入，避免立即被检测
