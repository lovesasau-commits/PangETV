package com.sasau.pangetv

import android.content.Intent
import android.os.Bundle
import android.view.LayoutInflater
import android.view.View
import android.widget.LinearLayout
import android.widget.TextView
import androidx.appcompat.app.AppCompatActivity
import androidx.core.content.ContextCompat
import androidx.lifecycle.lifecycleScope
import com.sasau.pangetv.databinding.ActivityMainBinding
import com.sasau.pangetv.model.Channel
import com.sasau.pangetv.playlist.PlaylistRepository
import com.sasau.pangetv.ui.LogoLoader
import kotlinx.coroutines.launch

/**
 * 首页（v1.2.0）。
 *
 * 交互约定：
 *  - 进来就是主页引导：品牌区 + 「常看频道」+ 「更多频道」，**没有中间栏目层**；
 *  - 常看频道按地区铺开，每个地区 3 个，官方台标按钮 + 中文名，点一下直接播；
 *  - 「全部频道」进二级页，那里才有分类 chip 与搜索。
 *
 * 遥控器：台标卡片可聚焦，上下键在卡片之间走，左右键在同一地区的 3 个台之间走。
 */
class MainActivity : AppCompatActivity() {

    private lateinit var binding: ActivityMainBinding
    private val repo by lazy { PlaylistRepository(this) }
    private lateinit var logoLoader: LogoLoader

    private var all: List<Channel> = emptyList()
    private var sourceLabel: String = ""

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        binding = ActivityMainBinding.inflate(layoutInflater)
        setContentView(binding.root)
        logoLoader = LogoLoader(this)

        binding.btnAll.setOnClickListener { openChannels(null) }
        loadChannels()
    }

    private fun loadChannels() {
        binding.progress.visibility = View.VISIBLE
        binding.tvEmpty.visibility = View.GONE
        lifecycleScope.launch {
            val (label, list) = repo.load()
            sourceLabel = label
            all = list
            renderHome()
            binding.progress.visibility = View.GONE
        }
    }

    private fun renderHome() {
        val container = binding.regionContainer
        container.removeAllViews()

        val picks = all.filter { it.pick }
        binding.tvEmpty.visibility = if (picks.isEmpty()) View.VISIBLE else View.GONE

        val byGroup = picks.groupBy { it.group }
        for ((region, en) in REGIONS) {
            val channels = byGroup[region]?.take(3) ?: continue
            container.addView(buildRegionHeader(region, en))
            container.addView(buildChannelRow(channels))
        }

        buildCategoryRow()
        binding.tvFooter.text = getString(R.string.home_footer, sourceLabel, all.size)
    }

    private fun buildRegionHeader(region: String, en: String): View {
        val view = LayoutInflater.from(this)
            .inflate(R.layout.item_region_header, binding.regionContainer, false)
        view.findViewById<TextView>(R.id.tvRegion).text = region
        view.findViewById<TextView>(R.id.tvRegionEn).text = en
        return view
    }

    private fun buildChannelRow(channels: List<Channel>): View {
        val row = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            layoutParams = LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT,
                LinearLayout.LayoutParams.WRAP_CONTENT
            )
        }
        channels.forEach { ch ->
            val card = LayoutInflater.from(this)
                .inflate(R.layout.item_pick_channel, row, false)
            card.findViewById<TextView>(R.id.tvName).text = ch.name
            logoLoader.load(ch.logo, card.findViewById(R.id.ivLogo), R.drawable.ic_channel_placeholder)
            card.setOnClickListener { PlayerActivity.start(this, ch) }
            row.addView(card)
        }
        return row
    }

    /** 底部「更多频道」：每个分类一个 chip，点进二级页并预选该分类。 */
    private fun buildCategoryRow() {
        val box = binding.categoryContainer
        box.removeAllViews()
        val regionNames = REGIONS.map { it.first }
        val groups = all.map { it.group }.distinct().filter { it !in regionNames }
        for ((i, g) in groups.withIndex()) {
            val chip = TextView(this).apply {
                text = g
                setTextColor(ContextCompat.getColor(this@MainActivity, R.color.fg))
                textSize = 13f
                setPadding(dp(16), dp(9), dp(16), dp(9))
                background = getDrawable(R.drawable.bg_chip)
                isFocusable = true
                isFocusableInTouchMode = true
                setOnClickListener { openChannels(g) }
                layoutParams = LinearLayout.LayoutParams(
                    LinearLayout.LayoutParams.WRAP_CONTENT,
                    LinearLayout.LayoutParams.WRAP_CONTENT
                ).apply { if (i > 0) marginStart = dp(8) }
            }
            box.addView(chip)
        }
    }

    private fun openChannels(group: String?) {
        val intent = Intent(this, ChannelsActivity::class.java)
        if (group != null) intent.putExtra(ChannelsActivity.EXTRA_GROUP, group)
        startActivity(intent)
    }

    private fun dp(v: Int): Int = (v * resources.displayMetrics.density).toInt()

    companion object {
        /** 首页地区顺序（8 个地区，每区 3 个常看台）。 */
        private val REGIONS = listOf(
            "中国" to "CHINA",
            "韩国" to "SOUTH KOREA",
            "日本" to "JAPAN",
            "美国" to "UNITED STATES",
            "法国" to "FRANCE",
            "德国" to "GERMANY",
            "英国" to "UNITED KINGDOM",
            "澳大利亚" to "AUSTRALIA"
        )
    }
}
