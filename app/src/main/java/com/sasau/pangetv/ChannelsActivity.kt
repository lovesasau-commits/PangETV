package com.sasau.pangetv

import android.os.Bundle
import android.text.Editable
import android.text.TextWatcher
import android.view.KeyEvent
import android.view.View
import android.widget.LinearLayout
import android.widget.PopupMenu
import android.widget.TextView
import androidx.appcompat.app.AlertDialog
import androidx.appcompat.app.AppCompatActivity
import androidx.core.content.ContextCompat
import androidx.lifecycle.lifecycleScope
import androidx.recyclerview.widget.LinearLayoutManager
import com.sasau.pangetv.databinding.ActivityChannelsBinding
import com.sasau.pangetv.model.Channel
import com.sasau.pangetv.model.Programme
import com.sasau.pangetv.playlist.EpgRepository
import com.sasau.pangetv.playlist.PlaylistRepository
import com.sasau.pangetv.ui.ChannelAdapter
import com.sasau.pangetv.ui.LogoLoader
import com.sasau.pangetv.ui.Row
import kotlinx.coroutines.launch

/**
 * 全部频道页（首页 → 本页 → 播放，共两级）。
 *
 *  - 顶部是分类 chip：全部 / 8 个地区 / 咪咕体育 / 赛事 / 韩国电台；
 *  - 搜索跨全部分类，清空搜索回到当前 chip；
 *  - 列表按分类插标题行，标题即 chip 名，不再重复一级入口。
 */
class ChannelsActivity : AppCompatActivity() {

    private lateinit var binding: ActivityChannelsBinding
    private val repo by lazy { PlaylistRepository(this) }
    private lateinit var logoLoader: LogoLoader
    private lateinit var adapter: ChannelAdapter

    private var all: List<Channel> = emptyList()
    private var epg: Map<String, List<Programme>> = emptyMap()
    private var groups: List<String> = emptyList()
    private var selectedGroup: String? = null
    private var query: String = ""

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        binding = ActivityChannelsBinding.inflate(layoutInflater)
        setContentView(binding.root)
        logoLoader = LogoLoader(this)
        adapter = ChannelAdapter(logoLoader) { ch -> PlayerActivity.start(this, ch) }

        binding.rvChannels.layoutManager = LinearLayoutManager(this)
        binding.rvChannels.adapter = adapter

        binding.btnBack.setOnClickListener { finish() }
        binding.btnMenu.setOnClickListener { showMenu(it) }

        binding.etSearch.addTextChangedListener(object : TextWatcher {
            override fun beforeTextChanged(s: CharSequence?, a: Int, b: Int, c: Int) = Unit
            override fun onTextChanged(s: CharSequence?, a: Int, b: Int, c: Int) = Unit
            override fun afterTextChanged(e: Editable?) {
                query = e?.toString()?.trim().orEmpty()
                render()
            }
        })

        val preset = intent.getStringExtra(EXTRA_GROUP)
        loadChannels(preset)
    }

    private fun loadChannels(preset: String?) {
        binding.progress.visibility = View.VISIBLE
        binding.tvEmpty.visibility = View.GONE
        lifecycleScope.launch {
            val (_, list) = repo.load()
            all = list
            groups = buildList {
                add(ALL)
                addAll(list.map { it.group }.distinct())
            }
            selectedGroup = when {
                preset != null && groups.contains(preset) -> preset
                else -> ALL
            }
            buildChips()
            render()
            binding.progress.visibility = View.GONE

            // 节目单后台拉取，失败无所谓
            val map = EpgRepository.load(this@ChannelsActivity)
            if (map.isNotEmpty()) {
                epg = map
                render()
            }
        }
    }

    private fun buildChips() {
        binding.chipGroup.removeAllViews()
        for (g in groups) {
            val chip = TextView(this).apply {
                text = if (g == ALL) getString(R.string.all_tab_all) else g
                setTextColor(ContextCompat.getColor(this@ChannelsActivity, R.color.fg))
                textSize = 13f
                setPadding(dp(15), dp(8), dp(15), dp(8))
                background = getDrawable(R.drawable.bg_chip)
                isSelected = g == selectedGroup
                isFocusable = true
                isFocusableInTouchMode = true
                setOnClickListener { selectGroup(g) }
                setOnKeyListener { _, keyCode, event ->
                    if (keyCode == KeyEvent.KEYCODE_DPAD_DOWN && event.action == KeyEvent.ACTION_DOWN) {
                        binding.rvChannels.requestFocus()
                        true
                    } else {
                        false
                    }
                }
                layoutParams = LinearLayout.LayoutParams(
                    LinearLayout.LayoutParams.WRAP_CONTENT,
                    LinearLayout.LayoutParams.WRAP_CONTENT
                ).apply { marginEnd = dp(8) }
            }
            binding.chipGroup.addView(chip)
        }
    }

    private fun selectGroup(g: String) {
        selectedGroup = g
        binding.etSearch.setText("")
        query = ""
        for (i in 0 until binding.chipGroup.childCount) {
            val chip = binding.chipGroup.getChildAt(i) as? TextView ?: continue
            chip.isSelected = groups.getOrNull(i) == g
        }
        render()
        binding.chipGroup.post {
            val idx = groups.indexOf(g)
            if (idx >= 0) binding.chipGroup.getChildAt(idx)?.requestFocus()
        }
    }

    private fun render() {
        val rows = ArrayList<Row>()
        if (query.isEmpty()) {
            val list = all.filter { it.group == selectedGroup }
            if (selectedGroup != ALL && list.isNotEmpty()) {
                rows.add(Row.Header(selectedGroup ?: "", list.size))
            }
            for (ch in list) rows.add(Row.Item(ch, EpgRepository.now(epg, ch)))
        } else {
            val seen = HashSet<String>()
            val hits = all.filter {
                it.name.contains(query, ignoreCase = true) ||
                        it.group.contains(query, ignoreCase = true) ||
                        (it.tvgId?.contains(query, ignoreCase = true) == true)
            }.filter { seen.add(it.name) }
            for (ch in hits) rows.add(Row.Item(ch, EpgRepository.now(epg, ch)))
        }
        adapter.submit(rows)
        binding.tvEmpty.visibility = if (rows.isEmpty()) View.VISIBLE else View.GONE
        binding.tvEmpty.text = getString(
            if (query.isEmpty()) R.string.empty_list else R.string.empty_search
        )
        binding.tvInfo.text = if (query.isEmpty()) {
            if (selectedGroup == ALL) {
                getString(R.string.group_info, getString(R.string.all_tab_all), rows.size)
            } else {
                getString(R.string.group_info, selectedGroup ?: "", rows.size)
            }
        } else {
            getString(R.string.group_info_search, query, rows.size)
        }
    }

    private fun showMenu(anchor: View) {
        val menu = PopupMenu(this, anchor)
        menu.menu.add(0, 1, 0, getString(R.string.menu_reload))
        menu.menu.add(0, 2, 1, getString(R.string.menu_source))
        menu.menu.add(0, 3, 2, getString(R.string.menu_about))
        menu.setOnMenuItemClickListener { item ->
            when (item.itemId) {
                1 -> {
                    loadChannels(selectedGroup)
                    true
                }
                2 -> {
                    showSourceDialog()
                    true
                }
                3 -> {
                    showAbout()
                    true
                }
                else -> false
            }
        }
        menu.show()
    }

    private fun showSourceDialog() {
        val input = android.widget.EditText(this).apply {
            setText(repo.remoteUrl())
            setHint(getString(R.string.dlg_source_hint))
            setPadding(dp(16), dp(12), dp(16), dp(4))
        }
        val wrap = LinearLayout(this).apply { addView(input) }
        AlertDialog.Builder(this)
            .setTitle(R.string.dlg_source_title)
            .setView(wrap)
            .setPositiveButton(R.string.action_save) { _, _ ->
                repo.setRemoteUrl(input.text.toString())
                loadChannels(selectedGroup)
            }
            .setNeutralButton(R.string.action_reset) { _, _ ->
                repo.setRemoteUrl("")
                loadChannels(selectedGroup)
            }
            .setNegativeButton(R.string.action_cancel, null)
            .show()
    }

    private fun showAbout() {
        val version = try {
            packageManager.getPackageInfo(packageName, 0).versionName ?: "1.2.0"
        } catch (_: Exception) {
            "1.2.0"
        }
        AlertDialog.Builder(this)
            .setTitle(R.string.app_name)
            .setMessage(getString(R.string.about_body, version))
            .setPositiveButton(R.string.action_ok, null)
            .show()
    }

    private fun dp(v: Int): Int = (v * resources.displayMetrics.density).toInt()

    companion object {
        const val EXTRA_GROUP = "preset_group"
        private const val ALL = "全部"
    }
}
