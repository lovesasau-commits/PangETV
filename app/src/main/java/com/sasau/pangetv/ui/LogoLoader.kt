package com.sasau.pangetv.ui

import android.content.Context
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.util.LruCache
import android.widget.ImageView
import java.io.File
import java.net.HttpURLConnection
import java.net.URL
import java.security.MessageDigest
import java.util.concurrent.Executors

/**
 * 台标加载器（内存缓存 + 磁盘缓存 + 线程池），不引入图片库。
 *
 * 三种来源：
 *  - `local:logos/xxx.png`：直接读 APK 内 assets，零网络依赖（首页常看频道用这个）
 *  - `http(s)://...`：远程拉取。**URL 的 path/query 先做 percent-encoding**
 *    （上游台标 URL 常带中文，未编码会直接抛异常）
 *  - 空 / 失败：占位图
 *
 * 磁盘缓存在 `cacheDir/logos/`，键是 URL 的 sha1，避免重复下载。
 */
class LogoLoader(context: Context) {

    private val appContext = context.applicationContext
    private val assets = appContext.assets

    /** 磁盘缓存目录：cacheDir/logos/ */
    private val diskDir: File = File(appContext.cacheDir, "logos")

    fun load(url: String?, target: ImageView, placeholder: Int) {
        target.tag = url
        if (url.isNullOrBlank()) {
            target.setImageResource(placeholder)
            return
        }

        // 1) 本地 assets
        if (url.startsWith(LOCAL_PREFIX)) {
            memory.get(url)?.let {
                target.setImageBitmap(it)
                return
            }
            target.setImageResource(placeholder)
            val path = url.removePrefix(LOCAL_PREFIX)
            pool.execute {
                val bmp = try {
                    assets.open(path).use { BitmapFactory.decodeStream(it) }
                } catch (_: Exception) {
                    null
                }
                if (bmp != null) {
                    memory.put(url, bmp)
                    target.post {
                        if (target.tag == url) target.setImageBitmap(bmp)
                    }
                }
            }
            return
        }

        // 2) 远程
        memory.get(url)?.let {
            target.setImageBitmap(it)
            return
        }
        target.setImageResource(placeholder)
        pool.execute {
            val bmp = fetchRemote(url) ?: return@execute
            memory.put(url, bmp)
            target.post {
                if (target.tag == url) target.setImageBitmap(bmp)
            }
        }
    }

    private fun fetchRemote(rawUrl: String): Bitmap? {
        val key = sha1(rawUrl)
        val file = File(diskDir, key)

        // 2a) 磁盘缓存
        if (file.exists() && file.length() > 0L) {
            val cached = try {
                BitmapFactory.decodeFile(file.absolutePath)
            } catch (_: Exception) {
                null
            }
            if (cached != null) return cached
        }

        // 2b) 网络
        val encoded = percentEncode(rawUrl)
        val data = try {
            val conn = URL(encoded).openConnection() as HttpURLConnection
            conn.connectTimeout = 10000
            conn.readTimeout = 10000
            conn.instanceFollowRedirects = true
            conn.setRequestProperty("User-Agent", UA)
            conn.setRequestProperty("Accept", "image/*,*/*")
            try {
                if (conn.responseCode !in 200..299) null
                else conn.inputStream.use { it.readBytes() }
            } finally {
                conn.disconnect()
            }
        } catch (_: Exception) {
            null
        } ?: return null

        val bmp = try {
            BitmapFactory.decodeByteArray(data, 0, data.size)
        } catch (_: Exception) {
            null
        }
        if (bmp != null) {
            try {
                diskDir.mkdirs()
                file.writeBytes(data)
            } catch (_: Exception) {
                // 落盘失败不影响显示
            }
        }
        return bmp
    }

    /** 把 URL 里的非 ASCII 字符（中文台标路径）转成 UTF-8 百分号编码。 */
    private fun percentEncode(raw: String): String {
        val sb = StringBuilder(raw.length + 24)
        var i = 0
        while (i < raw.length) {
            val c = raw[i]
            val safe =
                c in 'A'..'Z' || c in 'a'..'z' || c in '0'..'9' ||
                        c == '-' || c == '_' || c == '.' || c == '~' ||
                        c in "/:?#[]@!$&'()*+,;="
            when {
                safe -> {
                    sb.append(c); i++
                }
                // 已经编码过的 %xx 原样放行，避免二次编码
                c == '%' && i + 2 < raw.length &&
                        raw[i + 1] in "0123456789abcdefABCDEF" &&
                        raw[i + 2] in "0123456789abcdefABCDEF" -> {
                    sb.append(raw, i, i + 3); i += 3
                }
                else -> {
                    for (b in c.toString().toByteArray(Charsets.UTF_8)) {
                        sb.append('%')
                        sb.append(HEX[(b.toInt() shr 4) and 0x0F])
                        sb.append(HEX[b.toInt() and 0x0F])
                    }
                    i++
                }
            }
        }
        return sb.toString()
    }

    private fun sha1(s: String): String {
        val md = MessageDigest.getInstance("SHA-1")
        return md.digest(s.toByteArray(Charsets.UTF_8)).joinToString("") { "%02x".format(it) }
    }

    companion object {
        const val LOCAL_PREFIX = "local:"

        private const val UA = "Mozilla/5.0 (Linux; Android 13; PangETV) AppleWebKit/537.36 " +
                "(KHTML, like Gecko) Chrome/122.0 Safari/537.36"

        private const val HEX = "0123456789ABCDEF"

        /** 内存缓存全进程共享。 */
        private val memory = object : LruCache<String, Bitmap>(128) {}

        private val pool = Executors.newFixedThreadPool(4) { r ->
            Thread(r, "logo-loader").apply { isDaemon = true }
        }
    }
}
