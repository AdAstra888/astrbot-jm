#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
JMComic & PicACG 下载插件 - 3.6.4

3.6.4 修复（实测 1448634 空章节 0 页下载故障）：
- 修复 JM 部分 API 节点（如 www.cdnutc.club）对 /chapter 返回空 images=[] 时，旧版 jmcomic (<2.7.14) 不触发重试导致 0 秒结束且误报“请检查 dir_rule”的问题：在 ProgressDownloader.before_photo 主动检测空 page_arr 并自动轮换客户端域名重拉章节，无需强制升级 jmcomic 也能恢复下载
- 增强零图容错：若主线路未抛出异常但实际未下载到任何图片且磁盘无缓存，自动判定为线路失败并切换备用线路重试，同时在最终失败时透出真实节点错误与当前 jmcomic 版本
- /jm status 新增当前 jmcomic 版本显示，方便快速排查底层库版本；requirements.txt 最低版本提升至 jmcomic>=2.7.14

3.6.3 修复（第三轮深度源码审计）：
- 修复 JM 多章本子在未自定义 option_file 时沿用 jmcomic 默认 Bd/Pname 目录规则，导致不同本子的“第1話”等同名章节落入同一目录串页、复用旧本子图片及按章误计清理数量的问题（统一隔离为 Bd / Aid / {Pindex:03d}_{Pid}）
- 修复 JM 下载在主线路部分缺页并切换备用线路补采时，若备用线路抛错（如网页端仅登录可见或域名不可达）会直接丢弃主线路已下载图片并整本失败的问题
- 修复 JM 指定章节范围打包 ZIP 时误将同本子目录下历史缓存的其他章节一并打入压缩包，以及 ZIP 模式在无公共父目录时漏清理章节目录的问题
- 修复清空 jm_proxy 重载插件后 JmModuleConfig.DEFAULT_PROXIES 残留旧代理的问题；支持 jm_proxy 填写 host:port 自动补齐 http:// 以及 direct/none 强制直连
- 修复 PDF 缓存命中未刷新文件访问时间导致 LRU 退化为按创建时间淘汰，以及 _send_file 在极端并发清理下 stat() 未捕获异常的问题
- 修复哔咔命令行不支持空格分隔 --quality 60、显式 /pica s <数字> 被误当成序号下载、过期序号请求详情/章节无效发包，以及并发 401 重复登录与跨事件循环锁绑定问题

3.6.2 修复（第二轮深度源码审计）：
- 修复 _ProgressReporter.start_album 对未加载 page_arr 的 JmPhotoDetail 调用 len() 恒抛 TypeError 导致进度消息失效的问题，并补齐多线程锁保护与单章页数回填
- 增强 JM 部分失败容错：download_album 使用 check_exception=False，缺页时优先切备用线路补采缺失图片；彻底失效的单张 CDN 坏图跳过继续出 PDF/ZIP，不再整本报废
- 修复章节范围超出本子总章数时误走兜底目录或误报 dir_rule 错误的问题
- 修复哔咔单章拉取 pages 超时（TimeoutError）未按章跳过导致整本中断的问题
- 修复哔咔接口返回字符串 code 或缺少 code 时的 401/403 鉴权重试判断
- 修复清理排序并发删文件时 stat() 抛 FileNotFoundError，以及缓存命中发送失败仍写入已发记录的问题

3.6.1 修复：
- 修复 _call_jm_with_fallback 在事件循环同步调用 build_jm_client() 导致网络卡顿阻塞及跳过回退的问题
- 修复 jm_proxy 未同步到 JmModuleConfig.DEFAULT_PROXIES 导致网页端自动发现域名不走代理的问题
- 修复 enable_jm_log 重载后无法重新开启、option_file 列表型 domain 切换线路串域名的问题
- 修复 PDF 缓存命中及高并发下 _last_render_skipped 状态串读与非缓存超大原 PDF 残留问题
- 修复 /jm rand 首页已获候选但后续分页失败时整次中断的问题
- 修复哔咔纯 token 过期报错、pica_proxy 缺协议头报错及 help/stop 绕过访问控制的问题

3.6.0 主要变更（私聊定位 + 获取资源稳定性全面加固）：
- 私聊优先访问控制：新增 private_only（默认开启，仅限私聊）与 allowed_users 白名单
- JM WebUI 直配与自动容错：默认使用移动端 api 客户端，新增 jm_client_impl / jm_fallback_client / jm_proxy / jm_timeout / jm_retry_times / jm_domains / jm_cookies
- JM 请求与下载支持 api ⇄ html 自动故障切换，详情与封面下载补齐超时保护
- /jm rand 与 /pica rand 改为多候选预校验：遇到失效/仅登录可见本子自动跳过换下一本，不再把失败本子误标为已发送
- 哔咔支持分流通道配置（1/2/3）与故障自动轮换、清晰度配置、单图失败自动补采与坏图跳过
- PDF 渲染支持坏图/截断图容错跳过与无损模式异常自动回退重编码
- 修复 /jm 查询类命令未调用 event.stop_event() 导致透传给 AI 闲聊的问题
- 修复哔咔 sent_albums.json 重启丢记录、非连续章节缓存键撞号、关键词末尾数字误当页码、跨用户 PDF 缓存锁、误降级重试等 Bug
- 打通 /jm d、/pica z/d/eps 的临时序号快捷方式，新增 /jm status 运行状态诊断命令

3.5.0 主要变更（新增哔咔漫画）：
- 新增 /pica 命令族（下载 / 章节 / 搜索 / 详情 / 排行榜 / 随机 / 收藏 / 停止）
- 哔咔与 JM 共用并发闸门、PDF 缓存、清理策略和发送限制
- 哔咔配置：pica_account、pica_password、pica_token、pica_proxy、pica_concurrency
- 哔咔实现位于 pica/ 子包，登录后的 token 缓存在 cache/pica_token.json

3.4.0 主要变更（随机推荐与更简洁的帮助）：
- 新增 /jm rand，从榜单或搜索结果随机推荐，自动跳过已发过的本子
- 已发记录保存在下载目录的 sent_albums.json，最多保留 1000 条
- /jm help 按使用频率重排，只保留最常用的命令

3.3.0 主要变更（进度/停止/定时清理/操作简化）：
- 下载过程按章节/页数推送进度消息（可配置开关与最小间隔）
- 新增 /jm stop 停止当前下载（基于 jmcomic DownloadControl 协作取消）
- 新增 auto_cleanup_days 定时清理与 /jm clean 手动清理
- 只注册一个 /jm 命令 + 子命令（download/zip/search/rank/detail/stop/clean/help），
  避免多词命令在部分 AstrBot 版本匹配不到的问题
- 兼容保留 /jmz、/jms、/jmr 三个旧命令

3.2.0 主要变更（面向小群/个人使用）：
- 下载任务增加全局并发上限、同用户任务上限、同本子互斥锁和冷却时间
- PDF 生成移出事件循环（asyncio.to_thread），不再卡死整个 Bot
- 图片目录改为按章节对象精确推导，不再全盘扫描猜目录，避免发错本子或误删
- PDF 页序改为按章节顺序 + 自然排序，修复 1/10/2 乱序
- 相同本子/参数跨用户复用 PDF 缓存，重复请求不再重新下载
- 发送前检查文件大小，超限自动降级清晰度并给出明确提示
- 移除导入期自动 pip 安装，依赖改由 requirements.txt 管理
- 修复 ZIP 文件名被 with_suffix 截断的问题
"""

import asyncio
import copy
import inspect
import json
import os
import random
import re
import shutil
import tempfile
import threading
import time
import traceback
import weakref
import zipfile
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from astrbot.api import logger
from astrbot.api.event import AstrMessageEvent, filter
from astrbot.api.message_components import File, Plain
from astrbot.api.message_components import Image as MsgImage
from astrbot.api.star import Context, Star, register

try:
    from .pica.plugin import PicaMixin
except ImportError:  # 兼容以单文件方式加载的场景
    import sys as _sys

    _sys.path.insert(0, str(Path(__file__).resolve().parent))
    from pica.plugin import PicaMixin

try:
    import jmcomic  # noqa: F401  (供 create_option_by_file 等间接使用)
    from jmcomic import (
        DirRule,
        JmAlbumDetail,
        JmMagicConstants,
        JmModuleConfig,
        JmOption,
        JmcomicException,
        MissingAlbumPhotoException,
        RequestRetryAllFailException,
        create_option_by_file,
        download_album,
    )
    from jmcomic.jm_downloader import JmDownloader
    try:  # 2.7+ 才有协作取消能力，老版本降级为“只能等它跑完”
        from jmcomic import DownloadCancelledException, DownloadControl
    except ImportError:  # pragma: no cover
        class DownloadCancelledException(Exception):
            """老版本 jmcomic 的占位异常。"""

        DownloadControl = None
except ImportError as exc:  # pragma: no cover - 依赖缺失时给出明确提示
    raise ImportError(
        "缺少 jmcomic 依赖，请在 AstrBot 的 Python 环境中执行："
        "pip install -r requirements.txt"
    ) from exc

try:
    import img2pdf
    from PIL import Image as PILImage
    from PIL import ImageFile, ImageOps

    ImageFile.LOAD_TRUNCATED_IMAGES = True
    PDF_AVAILABLE = True
except ImportError:  # pragma: no cover
    img2pdf = None
    PILImage = None
    ImageFile = None
    ImageOps = None
    PDF_AVAILABLE = False
    logger.error("PDF 库未安装，请执行: pip install img2pdf Pillow")

VERSION = "3.6.4"
BASE_DIR = Path(__file__).resolve().parent
IMAGE_SUFFIXES = (".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp")
_NATURAL_SPLIT = re.compile(r"(\d+)")
_HAS_INITIAL_JM_PROXIES = hasattr(JmModuleConfig, "DEFAULT_PROXIES")
_INITIAL_JM_DEFAULT_PROXIES = (
    copy.deepcopy(getattr(JmModuleConfig, "DEFAULT_PROXIES", None))
    if _HAS_INITIAL_JM_PROXIES
    else None
)

try:
    _DOWNLOAD_ALBUM_PARAMS = inspect.signature(download_album).parameters
    _DOWNLOAD_ALBUM_HAS_CONTROL = "control" in _DOWNLOAD_ALBUM_PARAMS
    _DOWNLOAD_ALBUM_HAS_CHECK_EXCEPTION = "check_exception" in _DOWNLOAD_ALBUM_PARAMS
except (TypeError, ValueError):  # pragma: no cover
    _DOWNLOAD_ALBUM_HAS_CONTROL = False
    _DOWNLOAD_ALBUM_HAS_CHECK_EXCEPTION = False


class _JobCancelled(Exception):
    """插件内部的“用户已停止”信号。"""


class _ProgressReporter:
    """下载进度上报器：在 jmcomic 多线程工作池中调用，线程安全地回到事件循环发消息。"""

    def __init__(
        self,
        plugin: "JmComicPlugin",
        event: AstrMessageEvent,
        album_id: str,
        chapter_range: Optional[Tuple[int, int]],
        interval: int,
    ):
        self.plugin = plugin
        self.event = event
        self.album_id = album_id
        self.chapter_range = chapter_range
        self.interval = max(1, interval)
        self.loop = asyncio.get_running_loop()
        self.enabled = plugin.progress_updates
        self._lock = threading.Lock()
        self._last_emit = 0.0
        self.total_photos = 0
        self.total_images = 0
        self.done_photos = 0
        self.done_images = 0

    @staticmethod
    def _safe_photo_len(photo) -> int:
        try:
            return int(len(photo))
        except (TypeError, ValueError):
            return 0

    def reset(self):
        with self._lock:
            self._last_emit = 0.0
            self.total_photos = 0
            self.total_images = 0
            self.done_photos = 0
            self.done_images = 0

    def _emit(self, text: str):
        if not self.enabled:
            return
        try:
            asyncio.run_coroutine_threadsafe(
                self.plugin._safe_send(self.event, text), self.loop
            )
        except RuntimeError:  # 事件循环已关闭（插件卸载）
            pass

    def _throttled_locked(self) -> bool:
        now = time.monotonic()
        if now - self._last_emit < self.interval:
            return False
        self._last_emit = now
        return True

    def start_album(self, album):
        try:
            photos = self.plugin._select_photos(album, self.chapter_range)
            total_photos = len(photos)
            # 真实 JmAlbumDetail 在 before_album 时 photo.page_arr 尚未拉取（为 None），len(photo) 会抛 TypeError
            total_images = sum(self._safe_photo_len(photo) for photo in photos)
            if total_images <= 0 and self.chapter_range is None:
                try:
                    total_images = max(0, int(getattr(album, "page_count", 0) or 0))
                except (TypeError, ValueError):
                    total_images = 0
            title = str(getattr(album, "title", "") or "").strip()[:40] or self.album_id
            with self._lock:
                self.total_photos = total_photos
                self.total_images = total_images
                self._last_emit = time.monotonic()
            pages_desc = f" / {total_images} 页" if total_images > 0 else ""
            self._emit(
                f"开始下载《{title}》\n"
                f"共 {total_photos} 章{pages_desc}"
                f"（发送「/jm stop」可停止）"
            )
        except Exception as exc:  # 进度失败绝不影响下载
            logger.debug(f"初始化进度失败: {exc}")

    def on_photo_start(self, photo):
        """before_photo 时 photo.page_arr 已加载，可准确补充单章总页数。"""
        count = self._safe_photo_len(photo)
        if count <= 0:
            return
        with self._lock:
            if self.total_photos <= 1 and self.total_images <= 0:
                self.total_images = count

    def on_photo(self, photo):
        msg = None
        with self._lock:
            self.done_photos += 1
            if self.total_photos > 1 and self._throttled_locked():
                percent = min(100, int(self.done_photos * 100 / max(1, self.total_photos)))
                msg = f"进度 {self.done_photos}/{self.total_photos} 章（{percent}%）"
        if msg:
            self._emit(msg)

    def on_image(self):
        msg = None
        with self._lock:
            self.done_images += 1
            if self.total_photos <= 1 and self.total_images > 0 and self._throttled_locked():
                percent = min(100, int(self.done_images * 100 / max(1, self.total_images)))
                msg = f"进度 {self.done_images}/{self.total_images} 页（{percent}%）"
        if msg:
            self._emit(msg)

    def finish(self, text: str):
        self._emit(text)


@register("jmcomic_downloader", "JMComic 下载", "禁漫下载插件（支持范围下载、图文详情、智能清理）", VERSION)
class JmComicPlugin(PicaMixin, Star):
    def __init__(self, context: Context, config: dict = None):
        super().__init__(context)
        self.config = config or {}

        self.global_base_dir = self._resolve_download_dir()
        self.global_base_dir.mkdir(parents=True, exist_ok=True)

        self.cover_dir = self.global_base_dir / "covers"
        self.cover_dir.mkdir(parents=True, exist_ok=True)
        self.pdf_cache_dir = self.global_base_dir / "cache" / "pdfs"
        self.pdf_cache_dir.mkdir(parents=True, exist_ok=True)

        self.option_file = str(self.config.get("option_file", "") or "").strip()
        if self.option_file:
            option_path = Path(self.option_file).expanduser()
            if not option_path.is_absolute():
                option_path = BASE_DIR / option_path
            if option_path.exists():
                self.option_file = str(option_path)
            else:
                logger.warning(f"自定义 option 文件不存在，回退到 jmcomic 内置默认配置: {option_path}")
                self.option_file = ""

        self.cleanup_mode = str(self.config.get("cleanup_mode", "count")).lower()
        if self.cleanup_mode not in {"count", "after_send"}:
            logger.warning(f"未知清理模式 {self.cleanup_mode!r}，已回退为 count")
            self.cleanup_mode = "count"

        self.max_albums = self._config_int("max_albums", 10, 0)
        self.after_send_delay = self._config_int("after_send_delay", 10, 0)
        self.cover_keep_days = self._config_int("cover_keep_days", 7, 0)
        self.max_concurrent = self._config_int("max_concurrent", 1, 1)
        self.cooldown_seconds = self._config_int("cooldown_seconds", 15, 0)
        self.max_file_size_mb = self._config_int("max_file_size_mb", 90, 0)
        self.pdf_cache_max = self._config_int("pdf_cache_max", 30, 0)
        self.min_free_disk_mb = self._config_int("min_free_disk_mb", 200, 0)
        self.default_pdf_quality = max(1, min(100, self._config_int("default_pdf_quality", 85, 1)))
        self.private_only = self._config_bool("private_only", True)
        self.allowed_users = self._config_str_set("allowed_users")
        self.allowed_groups = self._config_str_set("allowed_groups")
        self.progress_updates = self._config_bool("progress_updates", True)
        self.progress_interval = self._config_int("progress_interval", 8, 3)
        self.auto_cleanup_days = self._config_int("auto_cleanup_days", 0, 0)

        jm_impl = str(self.config.get("jm_client_impl", "api") or "api").strip().lower()
        if jm_impl not in {"api", "html"}:
            logger.warning(f"未知 jm_client_impl={jm_impl!r}，已回退为 api")
            jm_impl = "api"
        self.jm_client_impl = jm_impl
        self.jm_fallback_client = self._config_bool("jm_fallback_client", True)
        self.jm_proxy = str(self.config.get("jm_proxy", "") or "").strip()
        self.jm_timeout = max(5, min(120, self._config_int("jm_timeout", 20, 5)))
        self.jm_retry_times = max(1, min(10, self._config_int("jm_retry_times", 5, 1)))
        self.jm_domains = self._config_str_list("jm_domains")
        self.jm_cookies = str(self.config.get("jm_cookies", "") or "").strip()
        self._last_render_skipped = 0
        self._apply_global_jm_proxy()

        self.sent_albums_path = self.global_base_dir / "sent_albums.json"
        self._sent_albums: Dict[str, float] = self._load_sent_albums()
        # 列表里的临时序号：{user_key: {"platform","ids","at"}}，只放内存，30 分钟过期
        self._recent_ids: Dict[str, Dict[str, Any]] = {}

        if self._config_bool("enable_jm_log", False):
            if hasattr(JmModuleConfig, "FLAG_ENABLE_JM_LOG"):
                JmModuleConfig.FLAG_ENABLE_JM_LOG = True
        else:
            JmModuleConfig.disable_jm_log()

        self._background_tasks: set = set()
        self._warmup_task: Optional[asyncio.Task] = None
        self._need_warmup = True
        self._sem: Optional[asyncio.Semaphore] = None
        self._album_locks: "weakref.WeakValueDictionary[str, asyncio.Lock]" = weakref.WeakValueDictionary()
        self._user_jobs: Dict[str, int] = {}
        self._last_request: Dict[str, float] = {}
        self._running_downloads = 0
        self._warned_no_bd = False
        self._active_jobs: Dict[str, Dict[str, Any]] = {}
        self._cancel_requests: set = set()

        self._warmup_task = self._start_task(self._warmup)
        if self._warmup_task is None:
            logger.warning("无事件循环，预热推迟到首次请求")
        self._start_task(self._maintenance_loop)

    # ------------------------------------------------------------------
    # 配置与基础设施
    # ------------------------------------------------------------------
    def _resolve_download_dir(self) -> Path:
        raw = str(self.config.get("download_dir", "./data/jm_downloads") or "./data/jm_downloads")
        path = Path(raw).expanduser()
        if path.is_absolute():
            return path
        return (Path.cwd() / path).resolve()

    def _config_int(self, key: str, default: int, minimum: int) -> int:
        try:
            value = int(self.config.get(key, default))
        except (TypeError, ValueError):
            logger.warning(f"配置项 {key} 不是整数，使用默认值 {default}")
            value = default
        return max(minimum, value)

    def _config_bool(self, key: str, default: bool) -> bool:
        raw = self.config.get(key, default)
        if isinstance(raw, bool):
            return raw
        if raw is None:
            return default
        return str(raw).strip().lower() in ("1", "true", "yes", "on", "是")

    def _config_str_list(self, key: str) -> List[str]:
        raw = self.config.get(key, [])
        if isinstance(raw, str):
            raw = raw.replace(",", " ").replace("\n", " ").split()
        if not isinstance(raw, (list, tuple, set)):
            return []
        result: List[str] = []
        seen = set()
        for item in raw:
            text = str(item).strip()
            if text and text not in seen:
                seen.add(text)
                result.append(text)
        return result

    def _config_str_set(self, key: str) -> set:
        return set(self._config_str_list(key))

    @staticmethod
    def _is_valid_sent_album_id(album_id: str) -> bool:
        return bool(re.fullmatch(r"(?:\d+|pica_[0-9a-f]{6,})", str(album_id).strip(), flags=re.IGNORECASE))

    def _load_sent_albums(self) -> Dict[str, float]:
        """读取「已经发过的本子」记录，用于随机推荐去重（兼容 JM 与哔咔）。"""
        try:
            if not self.sent_albums_path.is_file():
                return {}
            data = json.loads(self.sent_albums_path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            logger.warning(f"读取已发送记录失败，将重新开始记录: {exc}")
            return {}
        if not isinstance(data, dict):
            return {}
        result: Dict[str, float] = {}
        for key, value in data.items():
            key = str(key).strip()
            if not self._is_valid_sent_album_id(key):
                continue
            try:
                result[key] = float(value)
            except (TypeError, ValueError):
                result[key] = 0.0
        return result

    def _save_sent_albums(self):
        try:
            payload = json.dumps(self._sent_albums, ensure_ascii=False)
            temp_path = self.sent_albums_path.with_name(self.sent_albums_path.name + ".part")
            temp_path.write_text(payload, encoding="utf-8")
            os.replace(temp_path, self.sent_albums_path)
        except OSError as exc:
            logger.warning(f"保存已发送记录失败: {exc}")

    def _mark_album_sent(self, album_id: str):
        """记录已发送的本子；超过 1000 条时按时间淘汰最旧的。"""
        album_id = str(album_id).strip()
        # JM 的本子 ID 是纯数字；哔咔的是 24 位十六进制，统一加 pica_ 前缀隔离
        if not self._is_valid_sent_album_id(album_id):
            return
        self._sent_albums[album_id] = time.time()
        if len(self._sent_albums) > 1000:
            overflow = len(self._sent_albums) - 1000
            oldest = sorted(self._sent_albums.items(), key=lambda item: item[1])[:overflow]
            for key, _ in oldest:
                self._sent_albums.pop(key, None)
        self._save_sent_albums()

    def _start_task(self, async_func, *args):
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            return None
        task = loop.create_task(self._run_background(async_func, args))
        self._background_tasks.add(task)
        task.add_done_callback(self._background_tasks.discard)
        return task

    async def _run_background(self, async_func, args):
        """后台任务的统一兜底：异常写日志，并尽量把错误回给用户，避免「发完就没反应」。"""
        try:
            return await async_func(*args)
        except asyncio.CancelledError:
            raise
        except Exception as exc:  # noqa: BLE001
            logger.error(
                f"后台任务 {getattr(async_func, '__name__', async_func)} 执行失败: "
                f"{traceback.format_exc()}"
            )
            event = args[0] if args else None
            if hasattr(event, "send"):
                try:
                    await self._safe_send(event, f"命令执行出错: {exc}")
                except Exception:  # pragma: no cover
                    pass
            return None

    # ------------------------------------------------------------------
    # 临时序号（列表里第 N 本）
    # ------------------------------------------------------------------
    _alias_ttl = 30 * 60
    _alias_max_users = 200

    def _remember_ids(self, user_key: str, platform: str, ids: List[str]):
        """记住最近一次列表（搜索结果/排行榜/随机）里的本子 ID，供 /jm 3 这类短序号使用。"""
        cleaned = [str(item) for item in (ids or []) if str(item or "").strip()][:50]
        if not cleaned:
            return
        now = time.time()
        if len(self._recent_ids) >= self._alias_max_users:
            for key in sorted(self._recent_ids, key=lambda k: self._recent_ids[k]["at"])[
                : self._alias_max_users // 4
            ]:
                self._recent_ids.pop(key, None)
        self._recent_ids[user_key] = {"platform": platform, "ids": cleaned, "at": now}

    def _resolve_alias(self, user_key: str, platform: str, token: str) -> Optional[str]:
        """把「3」解析成上一次列表里第 3 本的 ID；不是合法序号就返回 None。"""
        text = str(token or "").strip()
        if not text.isdigit():
            return None
        entry = self._recent_ids.get(user_key)
        if not entry or entry.get("platform") != platform:
            return None
        if time.time() - float(entry.get("at") or 0) > self._alias_ttl:
            self._recent_ids.pop(user_key, None)
            return None
        ids = entry.get("ids") or []
        index = int(text)
        if 1 <= index <= len(ids):
            return str(ids[index - 1])
        return None

    async def _warmup(self):
        # 仅在网页端作为主线路且未指定自定义 option_file 时预热 HTML 域名，避免 api 模式下多余外网探测
        if self.jm_client_impl != "html" and not self.option_file:
            self._need_warmup = False
            return
        try:
            await asyncio.wait_for(
                asyncio.to_thread(JmModuleConfig.get_html_domain),
                timeout=15,
            )
            self._need_warmup = False
        except Exception as exc:
            logger.debug(f"预热域名失败（不影响后续按需发现）: {exc}")

    def _get_sem(self) -> asyncio.Semaphore:
        if self._sem is None:
            self._sem = asyncio.Semaphore(self.max_concurrent)
        return self._sem

    def _get_album_lock(self, key: str) -> asyncio.Lock:
        lock = self._album_locks.get(key)
        if lock is None:
            lock = asyncio.Lock()
            self._album_locks[key] = lock
        return lock

    def _safe_user_dir(self, user_id: str) -> str:
        safe = re.sub(r"[^a-zA-Z0-9_-]", "_", str(user_id or ""))
        return safe or "unknown_user"

    def _user_base_dir(self, user_id: str, create: bool = False) -> Path:
        user_dir = self.global_base_dir / self._safe_user_dir(user_id)
        if create:
            user_dir.mkdir(parents=True, exist_ok=True)
        return user_dir

    @staticmethod
    def _natural_key(path: Path) -> List[Tuple[int, Any]]:
        """自然排序：1.jpg < 2.jpg < 10.jpg，避免字符串排序造成的页序错乱。"""
        key: List[Tuple[int, Any]] = []
        for token in _NATURAL_SPLIT.split(str(path)):
            if token.isdigit():
                key.append((1, int(token)))
            else:
                key.append((0, token.lower()))
        return key

    @staticmethod
    def _is_within(path: Path, parent: Path) -> bool:
        try:
            resolved = path.resolve()
            parent_resolved = parent.resolve()
            return resolved != parent_resolved and parent_resolved in resolved.parents
        except (OSError, RuntimeError):
            return False

    def _iter_image_files(self, image_dir: Path) -> List[Path]:
        if not image_dir.is_dir():
            return []
        try:
            files = [
                Path(path)
                for path in image_dir.rglob("*")
                if path.is_file() and path.suffix.lower() in IMAGE_SUFFIXES
            ]
        except OSError as exc:
            logger.warning(f"扫描图片目录失败 {image_dir}: {exc}")
            return []
        return sorted(files, key=self._natural_key)

    @staticmethod
    def _stop_event(event: AstrMessageEvent):
        """明确告知 AstrBot 本条指令已由插件消费，避免透传给 LLM 触发闲聊。"""
        stopper = getattr(event, "stop_event", None)
        if callable(stopper):
            try:
                stopper()
            except Exception:
                pass

    def _check_access(self, event: AstrMessageEvent) -> Optional[str]:
        sender_id = str(event.get_sender_id() or "").strip()
        if self.allowed_users and sender_id not in self.allowed_users:
            return "你没有权限使用该插件"
        group_getter = getattr(event, "get_group_id", None)
        group_id = group_getter() if callable(group_getter) else None
        if not group_id:
            return None
        if self.private_only:
            return "本插件已设置为仅限私聊使用"
        if not self.allowed_groups:
            return None
        if str(group_id) in self.allowed_groups:
            return None
        return "本群未授权使用该插件"

    def _reserve_job(self, event: AstrMessageEvent) -> Optional[str]:
        """在事件循环内同步完成的“占位”，避免并发请求绕过限流。"""
        user_dir = self._safe_user_dir(event.get_sender_id())
        now = time.monotonic()
        last = self._last_request.get(user_dir, 0.0)
        if self.cooldown_seconds and now - last < self.cooldown_seconds:
            wait = int(self.cooldown_seconds - (now - last)) + 1
            return f"操作太频繁，请等待 {wait} 秒后再试"
        if self._user_jobs.get(user_dir, 0) >= 1:
            return "你还有下载任务在进行，请等待完成后再试"
        self._last_request[user_dir] = now
        self._user_jobs[user_dir] = self._user_jobs.get(user_dir, 0) + 1
        return None

    def _release_job(self, event: AstrMessageEvent):
        user_dir = self._safe_user_dir(event.get_sender_id())
        self._user_jobs[user_dir] = max(0, self._user_jobs.get(user_dir, 1) - 1)

    async def _safe_send(self, event: AstrMessageEvent, text: str):
        try:
            await event.send(event.plain_result(text))
        except Exception as exc:
            logger.error(f"发送消息失败: {exc}")

    # ------------------------------------------------------------------
    # jmcomic 选项与容错调用
    # ------------------------------------------------------------------
    @staticmethod
    def _parse_cookie_string(raw: str) -> Dict[str, str]:
        cookies: Dict[str, str] = {}
        for part in str(raw or "").split(";"):
            part = part.strip()
            if not part:
                continue
            if "=" in part:
                key, value = part.split("=", 1)
                key, value = key.strip(), value.strip()
                if key and value:
                    cookies[key] = value
            elif len(part) >= 8:
                cookies["AVS"] = part
        return cookies

    @staticmethod
    def _normalize_jm_proxy(raw: str) -> Any:
        proxy = str(raw or "").strip()
        if not proxy:
            return None
        lowered = proxy.lower()
        if lowered in {"direct", "none", "off", "直连"}:
            return {}
        if lowered in {"system", "clash", "v2ray", "fiddler"}:
            return lowered
        if "://" not in proxy:
            proxy = f"http://{proxy}"
        return {"http": proxy, "https": proxy}

    def _apply_global_jm_proxy(self):
        """把 jm_proxy 同步给 JmModuleConfig.DEFAULT_PROXIES，并在清空配置重载时恢复初始默认代理。"""
        proxies = self._normalize_jm_proxy(self.jm_proxy)
        if proxies is None:
            proxy_builder = getattr(jmcomic, "ProxyBuilder", None)
            sys_proxy_fn = getattr(proxy_builder, "system_proxy", None)
            if callable(sys_proxy_fn) and hasattr(JmModuleConfig, "DEFAULT_PROXIES"):
                try:
                    JmModuleConfig.DEFAULT_PROXIES = sys_proxy_fn()
                    return
                except Exception:
                    pass
            if _HAS_INITIAL_JM_PROXIES:
                JmModuleConfig.DEFAULT_PROXIES = copy.deepcopy(_INITIAL_JM_DEFAULT_PROXIES)
            return
        if not hasattr(JmModuleConfig, "DEFAULT_PROXIES") and not _HAS_INITIAL_JM_PROXIES:
            return
        if isinstance(proxies, dict):
            JmModuleConfig.DEFAULT_PROXIES = dict(proxies)
        elif isinstance(proxies, str):
            proxy_builder = getattr(jmcomic, "ProxyBuilder", None)
            build_by_str = getattr(proxy_builder, "build_by_str", None)
            if callable(build_by_str):
                try:
                    JmModuleConfig.DEFAULT_PROXIES = build_by_str(proxies)
                except Exception as exc:
                    logger.warning(f"同步全局 JM 代理失败: {exc}")

    def _build_jm_option_dict(self, impl: Optional[str] = None) -> Dict[str, Any]:
        active_impl = (impl or self.jm_client_impl or "api").strip().lower()
        if active_impl not in {"api", "html"}:
            active_impl = "api"
        meta_data: Dict[str, Any] = {"timeout": self.jm_timeout}
        proxies = self._normalize_jm_proxy(self.jm_proxy)
        if proxies is not None:
            meta_data["proxies"] = proxies
        cookies = self._parse_cookie_string(self.jm_cookies)
        if cookies:
            meta_data["cookies"] = cookies
        client_cfg: Dict[str, Any] = {
            "impl": active_impl,
            "retry_times": self.jm_retry_times,
            "postman": {"meta_data": meta_data},
        }
        if self.jm_domains:
            client_cfg["domain"] = {active_impl: list(self.jm_domains)}
        # 按本子 ID + 章节序号/章节 ID 严格分目录，彻底避免 jmcomic 默认 Bd/Pname 在多章本子“第1話”上跨本子串页
        return {
            "dir_rule": {"rule": "Bd / Aid / {Pindex:03d}_{Pid}"},
            "client": client_cfg,
        }

    def _jm_candidate_impls(self) -> List[str]:
        primary = self.jm_client_impl if self.jm_client_impl in {"api", "html"} else "api"
        if not self.jm_fallback_client:
            return [primary]
        secondary = "html" if primary == "api" else "api"
        return [primary, secondary]

    async def _get_option(
        self, user_id: str = None, impl_override: Optional[str] = None
    ) -> Optional["JmOption"]:
        if self._need_warmup and (self._warmup_task is None or self._warmup_task.done()):
            self._warmup_task = self._start_task(self._warmup)
        try:
            if self.option_file and Path(self.option_file).exists():
                option = await asyncio.to_thread(create_option_by_file, self.option_file)
                if impl_override and hasattr(option, "client") and hasattr(option.client, "impl"):
                    original_impl = str(getattr(option.client, "impl", "") or "").strip().lower()
                    if original_impl != impl_override:
                        option.client.impl = impl_override
                        # 若自定义 option_file 的 domain 写成 list/str，切换线路时清掉以免把网页域名喂给 api
                        existing_domain = getattr(option.client, "domain", None)
                        if isinstance(existing_domain, (list, str)):
                            option.client.domain = []
            else:
                option_dict = self._build_jm_option_dict(impl=impl_override)
                construct = getattr(JmOption, "construct", None)
                if callable(construct):
                    option = await asyncio.to_thread(construct, option_dict, cover_default=True)
                else:
                    option = await asyncio.to_thread(JmOption.default)
            if option is None:
                return None
            if hasattr(option, "dir_rule") and option.dir_rule is not None:
                option.dir_rule.base_dir = str(self._user_base_dir(user_id, create=True))
                try:
                    rule_dsl = str(getattr(option.dir_rule, "rule_dsl", "") or "")
                    if rule_dsl and "Bd" not in rule_dsl and not self._warned_no_bd:
                        self._warned_no_bd = True
                        logger.warning(
                            "自定义 option_file 的 dir_rule 未包含 Bd（基础目录规则），"
                            f"下载文件可能落在 {option.dir_rule.base_dir} 之外，插件将跳过自动清理"
                        )
                except Exception:
                    pass
            return option
        except Exception as exc:
            logger.error(f"创建 JmOption 失败: {exc}")
            return None

    async def _get_option_for_impl(self, user_id: str = None, impl: Optional[str] = None):
        try:
            return await self._get_option(user_id, impl_override=impl)
        except TypeError:
            return await self._get_option(user_id)

    async def _run_sync(self, func, *args, **kwargs):
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(None, lambda: func(*args, **kwargs))

    async def _safe_call(self, func, *args, **kwargs):
        try:
            return await self._run_sync(func, *args, **kwargs)
        except (DownloadCancelledException, _JobCancelled):
            raise
        except MissingAlbumPhotoException as exc:
            raise RuntimeError(f"本子/章节不存在或需要登录态: {exc}") from exc
        except RequestRetryAllFailException as exc:
            raise RuntimeError(f"请求多次重试仍失败（请检查网络/代理或稍后再试）: {exc}") from exc
        except JmcomicException as exc:
            raise RuntimeError(f"jmcomic 错误: {exc}") from exc
        except Exception as exc:
            logger.error(traceback.format_exc())
            raise RuntimeError(f"未知错误: {exc}") from exc

    async def _safe_call_with_timeout(self, func, timeout: int, *args, **kwargs):
        try:
            return await asyncio.wait_for(self._run_sync(func, *args, **kwargs), timeout=timeout)
        except asyncio.TimeoutError:
            raise TimeoutError(f"操作超时（{timeout}秒）") from None
        except (DownloadCancelledException, _JobCancelled):
            raise
        except MissingAlbumPhotoException:
            raise
        except RequestRetryAllFailException:
            raise
        except JmcomicException:
            raise
        except Exception as exc:
            logger.error(traceback.format_exc())
            raise exc

    async def _call_jm_with_fallback(
        self,
        user_id: str,
        action_name: str,
        invoke,
        timeout: Optional[int] = None,
    ):
        """按主/备客户端顺序执行 JM 请求，build_jm_client 放入线程池并受超时与自动回退保护。"""
        effective_timeout = timeout or max(45, self.jm_timeout * 2)
        impls = self._jm_candidate_impls()
        last_exc: Optional[Exception] = None
        for index, impl in enumerate(impls):
            option = await self._get_option_for_impl(user_id, impl)
            if option is None:
                last_exc = RuntimeError("无法创建下载配置")
                continue
            try:
                def _run_with_client(o=option):
                    c = o.build_jm_client()
                    return invoke(c, o), c

                result, client = await self._safe_call_with_timeout(
                    _run_with_client,
                    effective_timeout,
                )
                return result, option, client, impl
            except (DownloadCancelledException, _JobCancelled, asyncio.CancelledError):
                raise
            except Exception as exc:
                last_exc = exc
                if index + 1 < len(impls):
                    next_impl = impls[index + 1]
                    logger.warning(
                        f"JM {action_name} 使用 {impl} 线路失败（{exc}），自动切换 {next_impl} 重试"
                    )
                    await asyncio.sleep(0.6)
                    continue
                raise
        raise last_exc or RuntimeError(f"JM {action_name} 失败")

    # ------------------------------------------------------------------
    # 图片目录与 PDF
    # ------------------------------------------------------------------
    def _select_photos(self, album, chapter_range: Optional[Tuple[int, int]]) -> List[Any]:
        total = len(album)
        photos = [album[index] for index in range(total)]
        if chapter_range:
            start, end = chapter_range
            photos = photos[max(0, start - 1):min(total, end)]
        return photos

    def _collect_album_images(self, option: "JmOption", photos: List[Any]) -> Tuple[List[Path], List[Path]]:
        """按章节顺序收集图片，目录由 jmcomic 的 dir_rule 精确推导。"""
        files: List[Path] = []
        dirs: List[Path] = []
        seen_dirs = set()
        seen_files = set()
        for photo in photos:
            try:
                photo_dir = Path(option.decide_image_save_dir(photo))
            except Exception as exc:
                logger.warning(f"推导章节目录失败: {exc}")
                continue
            try:
                resolved_dir = photo_dir.resolve()
            except OSError:
                resolved_dir = photo_dir
            if resolved_dir in seen_dirs:
                continue
            seen_dirs.add(resolved_dir)
            dirs.append(resolved_dir)
            for file in self._iter_image_files(resolved_dir):
                try:
                    resolved_file = file.resolve()
                except OSError:
                    resolved_file = file
                if resolved_file in seen_files:
                    continue
                seen_files.add(resolved_file)
                files.append(resolved_file)
        return files, dirs

    def _fallback_album_dir(self, user_id: str, album_id: str) -> Optional[Path]:
        """兜底：只认本子 ID 命中且目录唯一的候选，绝不“按最近修改”跨本子取图。"""
        root = self._user_base_dir(user_id)
        if not root.is_dir():
            return None
        try:
            candidates = {
                path.resolve()
                for path in root.rglob(f"*{album_id}*")
                if path.is_dir() and path != root and self._iter_image_files(path)
            }
        except OSError as exc:
            logger.warning(f"兜底扫描目录失败: {exc}")
            return None
        if len(candidates) != 1:
            return None
        folder = candidates.pop()
        logger.warning(f"使用兜底目录（仅 ID 命中且唯一）: {folder}")
        return folder

    def _common_album_root(self, dirs: List[Path], user_dir: Path) -> Optional[Path]:
        if not dirs:
            return None
        try:
            common = Path(os.path.commonpath([str(path) for path in dirs]))
        except ValueError:
            return None
        if not self._is_within(common, user_dir):
            return None
        return common

    @staticmethod
    def _pdf_key(
        album_id: str,
        chapter_range: Optional[Tuple[int, int]],
        quality: int,
        max_size: int,
        spec_override: Optional[str] = None,
    ) -> str:
        token = re.sub(r"[^0-9A-Za-z_-]", "_", str(album_id))[:64] or "album"
        if spec_override and str(spec_override).strip().lower() not in ("", "all", "*", "全部"):
            clean_spec = re.sub(r"[^0-9A-Za-z_-]", "_", str(spec_override).strip())[:48]
            suffix = f"_{clean_spec}" if clean_spec else ""
        else:
            suffix = f"_{chapter_range[0]}-{chapter_range[1]}" if chapter_range else ""
        return f"{token}{suffix}_q{quality}_s{max_size}"

    def _pdf_output_path(
        self,
        user_id: str,
        album_id: str,
        chapter_range: Optional[Tuple[int, int]],
        quality: int,
        max_size: int,
        spec_override: Optional[str] = None,
    ) -> Tuple[Path, bool]:
        key = self._pdf_key(album_id, chapter_range, quality, max_size, spec_override=spec_override)
        if self.pdf_cache_max > 0:
            return self.pdf_cache_dir / f"{key}.pdf", True
        return self._user_base_dir(user_id, create=True) / "pdfs" / f"{key}.pdf", False

    @staticmethod
    def _safe_mtime(path: Path) -> float:
        try:
            return path.stat().st_mtime
        except OSError:
            return 0.0

    @staticmethod
    def _touch_file(path: Path):
        try:
            os.utime(path, None)
        except OSError:
            pass

    def _prune_pdf_cache(self):
        if self.pdf_cache_max <= 0:
            return
        try:
            files = sorted(
                (path for path in self.pdf_cache_dir.glob("*.pdf") if path.is_file()),
                key=self._safe_mtime,
                reverse=True,
            )
        except OSError as exc:
            logger.warning(f"清理 PDF 缓存失败: {exc}")
            return
        for old in files[self.pdf_cache_max:]:
            try:
                old.unlink()
                logger.info(f"已清理 PDF 缓存: {old.name}")
            except OSError as exc:
                logger.warning(f"删除 PDF 缓存失败 {old}: {exc}")

    @staticmethod
    def _flatten_for_pdf(image):
        if image.mode in ("RGBA", "LA") or (image.mode == "P" and "transparency" in image.info):
            rgba = image.convert("RGBA")
            background = PILImage.new("RGB", rgba.size, (255, 255, 255))
            background.paste(rgba, mask=rgba.getchannel("A"))
            return background
        if image.mode != "RGB":
            return image.convert("RGB")
        return image

    def _render_pdf(
        self,
        image_files: List[Path],
        output_pdf: Path,
        quality: int,
        max_size: int,
    ) -> Tuple[bool, str]:
        """同步执行，调用方必须放到线程里跑。"""
        ok, error, skipped = self._render_pdf_detailed(image_files, output_pdf, quality, max_size)
        self._last_render_skipped = skipped
        return ok, error

    def _render_pdf_detailed(
        self,
        image_files: List[Path],
        output_pdf: Path,
        quality: int,
        max_size: int,
    ) -> Tuple[bool, str, int]:
        """同步生成 PDF：单张损坏/截断图片自动跳过，无损模式异常时自动降级重编码，避免整本失败。"""
        if not PDF_AVAILABLE:
            return False, "PDF 库未安装", 0
        workdir: Optional[str] = None
        skipped = 0
        try:
            output_pdf.parent.mkdir(parents=True, exist_ok=True)

            def make_workdir() -> str:
                # 临时文件放在输出目录旁边：同盘、无跨卷问题，也不受系统临时目录权限影响。
                # 不用 mkdtemp：某些 Windows 受限环境里它建出来的目录当场不可写。
                for _ in range(8):
                    candidate = output_pdf.parent / f".jm_pdf_{os.getpid()}_{time.time_ns()}"
                    try:
                        candidate.mkdir()
                    except FileExistsError:
                        continue
                    except OSError:
                        break
                    return str(candidate)
                return tempfile.mkdtemp(prefix="jm_pdf_")

            def encode_all_via_pil(files: List[Path], target_quality: int, target_max_size: int) -> Tuple[List[str], int]:
                nonlocal workdir
                if workdir is None:
                    workdir = make_workdir()
                resample = getattr(PILImage, "Resampling", PILImage).LANCZOS
                encoded: List[str] = []
                bad_count = 0
                for index, file in enumerate(files):
                    try:
                        if not file.is_file() or file.stat().st_size == 0:
                            bad_count += 1
                            continue
                        with PILImage.open(file) as image:
                            image.load()
                            work = ImageOps.exif_transpose(image)
                            work = self._flatten_for_pdf(work)
                            if target_max_size > 0:
                                work.thumbnail((target_max_size, target_max_size), resample)
                            target = Path(workdir) / f"{index:05d}.jpg"
                            work.save(target, "JPEG", quality=target_quality, optimize=True)
                            encoded.append(str(target))
                    except Exception as img_exc:
                        bad_count += 1
                        logger.warning(f"跳过损坏图片 {file.name}: {img_exc}")
                return encoded, bad_count

            paths: List[str] = []
            lossless = max_size <= 0 and quality >= 95
            if lossless:
                # 原图直通：JPEG 不重新编码，PDF 体积可控且无二次损失
                for file in image_files:
                    try:
                        if not file.is_file() or file.stat().st_size == 0:
                            skipped += 1
                            continue
                        if file.suffix.lower() in (".jpg", ".jpeg"):
                            paths.append(str(file))
                        else:
                            if workdir is None:
                                workdir = make_workdir()
                            target = Path(workdir) / f"{len(paths):05d}.jpg"
                            with PILImage.open(file) as image:
                                image.load()
                                self._flatten_for_pdf(image).save(target, "JPEG", quality=95)
                            paths.append(str(target))
                    except Exception as img_exc:
                        skipped += 1
                        logger.warning(f"跳过损坏图片 {file.name}: {img_exc}")
            else:
                paths, skipped = encode_all_via_pil(image_files, quality, max_size)

            if not paths:
                return False, "没有可用于生成 PDF 的有效图片", skipped

            try:
                with open(output_pdf, "wb") as stream:
                    # img2pdf 的 *images 是可变参数，传列表会被当成单个对象而产出空 PDF
                    img2pdf.convert(*paths, outputstream=stream)
            except Exception as convert_exc:
                if not lossless:
                    raise
                # 无损直通遇到异常 JPEG（如 CMYK/带透明通道/异常头）时自动回退为 PIL 重编码
                logger.warning(f"原图直通转 PDF 失败，自动回退重编码: {convert_exc}")
                paths, skipped = encode_all_via_pil(image_files, 92, 0)
                if not paths:
                    return False, f"PDF 转换失败且无有效图片: {convert_exc}", skipped
                with open(output_pdf, "wb") as stream:
                    img2pdf.convert(*paths, outputstream=stream)

            if output_pdf.stat().st_size < 200:
                return False, f"PDF 内容异常（{output_pdf.stat().st_size} 字节）", skipped
            return True, "", skipped
        except Exception as exc:
            logger.error(f"PDF 生成失败: {exc}\n{traceback.format_exc()}")
            return False, str(exc), skipped
        finally:
            if workdir:
                shutil.rmtree(workdir, ignore_errors=True)

    async def _build_pdf(
        self,
        user_id: str,
        album_id: str,
        chapter_range: Optional[Tuple[int, int]],
        quality: int,
        max_size: int,
        image_files: List[Path],
        spec_override: Optional[str] = None,
        job: Optional[Dict[str, Any]] = None,
    ) -> Optional[Path]:
        self._last_render_skipped = 0
        if job is not None:
            job["render_skipped"] = 0
        target, cacheable = self._pdf_output_path(
            user_id, album_id, chapter_range, quality, max_size, spec_override=spec_override
        )
        if cacheable and target.exists() and self._safe_mtime(target) > 0 and target.stat().st_size > 0:
            self._touch_file(target)
            logger.info(f"命中 PDF 缓存: {target.name}")
            return target
        target.parent.mkdir(parents=True, exist_ok=True)
        temp_target = target.with_name(target.name + ".part")
        ok, error, skipped = await asyncio.to_thread(
            self._render_pdf_detailed, image_files, temp_target, quality, max_size
        )
        self._last_render_skipped = skipped
        if job is not None:
            job["render_skipped"] = skipped
        if not ok:
            temp_target.unlink(missing_ok=True)
            raise RuntimeError(f"PDF 生成失败: {error}")
        os.replace(temp_target, target)
        if cacheable:
            self._prune_pdf_cache()
        return target

    # ------------------------------------------------------------------
    # 打包
    # ------------------------------------------------------------------
    def _zip_path(
        self,
        user_dir: Path,
        album_id: str,
        chapter_range: Optional[Tuple[int, int]],
        spec_override: Optional[str] = None,
    ) -> Path:
        token = re.sub(r"[^0-9A-Za-z_-]", "_", str(album_id))[:64] or "album"
        if spec_override and str(spec_override).strip().lower() not in ("", "all", "*", "全部"):
            clean_spec = re.sub(r"[^0-9A-Za-z_-]", "_", str(spec_override).strip())[:48]
            suffix = f"_{clean_spec}" if clean_spec else ""
        else:
            suffix = f"_{chapter_range[0]}-{chapter_range[1]}" if chapter_range else ""
        return user_dir / f"{token}{suffix}.zip"

    def _write_zip(self, base: Path, dirs: List[Path], zip_path: Path) -> int:
        count = 0
        zip_path.parent.mkdir(parents=True, exist_ok=True)
        temp_zip = zip_path.with_name(zip_path.name + ".part")
        try:
            with zipfile.ZipFile(temp_zip, "w", zipfile.ZIP_DEFLATED) as archive:
                for folder in dirs:
                    for file in self._iter_image_files(folder):
                        try:
                            arcname = str(file.relative_to(base))
                        except ValueError:
                            arcname = file.name
                        archive.write(file, arcname)
                        count += 1
            if count == 0:
                temp_zip.unlink(missing_ok=True)
                return 0
            os.replace(temp_zip, zip_path)
            return count
        finally:
            temp_zip.unlink(missing_ok=True)

    # ------------------------------------------------------------------
    # 下载任务
    # ------------------------------------------------------------------
    def _create_range_downloader(self, start: int, end: int):
        class RangeDownloader(JmDownloader):
            def do_filter(self, detail):
                if detail.is_album():
                    album_len = len(detail)
                    begin = max(0, start - 1)
                    finish = min(album_len, end)
                    if begin >= finish:
                        return []
                    return detail[begin:finish]
                return detail

        return RangeDownloader

    def _create_downloader(
        self,
        chapter_range: Optional[Tuple[int, int]],
        reporter: "_ProgressReporter",
        cancel_event: Optional[threading.Event] = None,
    ):
        base_class = (
            self._create_range_downloader(*chapter_range) if chapter_range else JmDownloader
        )
        domain_lock = threading.Lock()

        class ProgressDownloader(base_class):
            def _retry_empty_photo_if_needed(self, photo):
                """兼容旧版 jmcomic (<2.7.14)：部分 JM API 节点对 /chapter 会返回空 images=[]。
                在此主动轮换客户端域名重拉章节，避免静默下载 0 页；若全部节点仍为空则抛错触发回退。
                """
                page_arr = getattr(photo, "page_arr", None)
                if not isinstance(page_arr, (list, tuple)) or len(page_arr) > 0:
                    return
                client = getattr(self, "client", None)
                get_photo_detail = getattr(client, "get_photo_detail", None)
                photo_id = getattr(photo, "photo_id", None) or getattr(photo, "id", None)
                if not callable(get_photo_detail) or not photo_id:
                    return
                with domain_lock:
                    cur_arr = getattr(photo, "page_arr", None)
                    if isinstance(cur_arr, (list, tuple)) and len(cur_arr) > 0:
                        return
                    domains = list(getattr(client, "domain_list", None) or [])
                    attempts = max(1, min(len(domains) - 1, 4)) if len(domains) > 1 else 1
                    for attempt in range(attempts):
                        if cancel_event is not None and cancel_event.is_set():
                            raise _JobCancelled()
                        if len(domains) > 1:
                            bad_domain = domains[0]
                            record_fail = getattr(client, "_record_domain_failure", None)
                            if callable(record_fail):
                                try:
                                    record_fail(bad_domain, False)
                                except Exception:
                                    pass
                            domains = domains[1:] + domains[:1]
                            client.domain_list = list(domains)
                            logger.warning(
                                f"章节 {photo_id} 返回空图片列表（节点 {bad_domain} 数据不完整），"
                                f"自动切换节点 {domains[0]} 重试（{attempt + 1}/{attempts}）"
                            )
                        else:
                            logger.warning(
                                f"章节 {photo_id} 返回空图片列表，尝试重新拉取（{attempt + 1}/{attempts}）"
                            )
                        orig_cache = getattr(client, "CLIENT_CACHE", None)
                        try:
                            if orig_cache is not None:
                                client.CLIENT_CACHE = None
                            refetched = get_photo_detail(photo_id, False)
                        except Exception as exc:
                            logger.warning(f"章节 {photo_id} 切换节点重拉失败: {exc}")
                            continue
                        finally:
                            if orig_cache is not None:
                                client.CLIENT_CACHE = orig_cache
                        new_arr = getattr(refetched, "page_arr", None)
                        if isinstance(new_arr, (list, tuple)) and len(new_arr) > 0:
                            saved_album = getattr(photo, "from_album", None)
                            saved_path = getattr(photo, "save_path", "")
                            refetched.from_album = saved_album
                            photo.__dict__.update(refetched.__dict__)
                            if saved_path and not getattr(photo, "save_path", ""):
                                photo.save_path = saved_path
                            logger.info(
                                f"章节 {photo_id} 切换节点重拉成功，获取到 {len(new_arr)} 页图片"
                            )
                            return
                raise RuntimeError(
                    f"章节 {photo_id} 多个节点均返回空图片列表（JM 节点数据不完整）"
                )

            def before_album(self, album):
                parent = getattr(super(), "before_album", None)
                if parent is not None:
                    parent(album)
                reporter.start_album(album)

            def before_photo(self, photo):
                self._retry_empty_photo_if_needed(photo)
                parent = getattr(super(), "before_photo", None)
                if parent is not None:
                    parent(photo)
                reporter.on_photo_start(photo)

            def after_photo(self, photo):
                parent = getattr(super(), "after_photo", None)
                if parent is not None:
                    parent(photo)
                reporter.on_photo(photo)

            def after_image(self, image, img_save_path):
                parent = getattr(super(), "after_image", None)
                if parent is not None:
                    parent(image, img_save_path)
                reporter.on_image()

        return ProgressDownloader

    def _free_space_mb(self) -> Optional[float]:
        try:
            return shutil.disk_usage(self.global_base_dir).free / (1024 * 1024)
        except OSError:
            return None

    def _over_limit(self, path: Path) -> bool:
        if self.max_file_size_mb <= 0:
            return False
        try:
            return path.stat().st_size > self.max_file_size_mb * 1024 * 1024
        except OSError:
            return False

    async def _send_file(self, event: AstrMessageEvent, path: Path, caption: str) -> bool:
        try:
            size_mb = path.stat().st_size / (1024 * 1024)
        except OSError as exc:
            logger.error(f"读取待发送文件失败 {path}: {exc}")
            await self._safe_send(event, f"发送文件失败：文件不存在或无法读取（{exc}）")
            return False
        if self._over_limit(path):
            await self._safe_send(
                event,
                f"{caption}\n文件大小 {size_mb:.1f} MB，超过发送上限 "
                f"{self.max_file_size_mb} MB。请降低清晰度后重试，例如："
                f"在下载命令后加 --quality=60 --max-size=1600",
            )
            return False
        try:
            await event.send(
                event.chain_result([Plain(caption), File(file=str(path), name=path.name)])
            )
            return True
        except Exception as exc:
            logger.error(f"发送文件失败 {path}: {exc}")
            await self._safe_send(event, f"发送文件失败: {exc}")
            return False

    async def _download_album_task(
        self,
        event: AstrMessageEvent,
        album_id: str,
        pack: bool,
        chapter_range: Optional[Tuple[int, int]],
        quality: int,
        max_size: int,
    ):
        user_id = event.get_sender_id()
        user_key = self._safe_user_dir(user_id)
        if not pack and self.pdf_cache_max > 0:
            # PDF 缓存为全局共享路径。跨用户同参数请求也必须串行，避免竞争写同一个 .part 文件。
            cache_key = self._pdf_key(album_id, chapter_range, quality, max_size)
            lock_key = f"pdf-cache:{cache_key}"
        else:
            lock_key = f"{user_key}:{album_id}"
        lock = self._get_album_lock(lock_key)
        cleanup_targets: List[Path] = []
        job: Dict[str, Any] = {
            "album_id": album_id,
            "cancel": threading.Event(),
            "control": None,
            "started": time.time(),
            "stage": "排队中",
        }
        self._active_jobs[user_key] = job
        try:
            if user_key in self._cancel_requests:
                self._cancel_requests.discard(user_key)
                await self._safe_send(event, f"已取消排队中的任务 {album_id}")
                return

            if not pack:
                cached, cacheable = self._pdf_output_path(user_id, album_id, chapter_range, quality, max_size)
                if cacheable and cached.exists() and self._safe_mtime(cached) > 0 and cached.stat().st_size > 0:
                    self._touch_file(cached)
                    if await self._send_file(event, cached, f"本子 {album_id} 下载完成（缓存命中，质量={quality}）："):
                        self._mark_album_sent(album_id)
                    return

            free_mb = self._free_space_mb()
            if self.min_free_disk_mb and free_mb is not None and free_mb < self.min_free_disk_mb:
                await self._safe_send(
                    event,
                    f"磁盘剩余空间不足（{free_mb:.0f} MB < {self.min_free_disk_mb} MB），已取消下载",
                )
                return

            if self._running_downloads >= self.max_concurrent:
                await self._safe_send(
                    event,
                    f"当前有 {self._running_downloads} 个任务在进行，已加入队列，请稍候…",
                )

            async with lock:
                if not pack:
                    cached, cacheable = self._pdf_output_path(
                        user_id, album_id, chapter_range, quality, max_size
                    )
                    if cacheable and cached.exists() and self._safe_mtime(cached) > 0 and cached.stat().st_size > 0:
                        self._touch_file(cached)
                        if await self._send_file(
                            event, cached, f"本子 {album_id} 下载完成（缓存命中，质量={quality}）："
                        ):
                            self._mark_album_sent(album_id)
                        return

                async with self._get_sem():
                    if job["cancel"].is_set():
                        raise _JobCancelled()
                    self._running_downloads += 1
                    try:
                        cleanup_targets = await self._download_and_send(
                            event, album_id, pack, chapter_range, quality, max_size, job
                        )
                    finally:
                        self._running_downloads -= 1

            if job["cancel"].is_set():
                await self._safe_send(
                    event, f"已停止下载 {album_id}（已下载的图片保留在磁盘，可重新发起继续）"
                )
                return

            if cleanup_targets:
                if self.cleanup_mode == "after_send":
                    self._start_task(self._delete_after_send, user_id, cleanup_targets)
                else:
                    self._start_task(self._cleanup_old_albums, user_id)
        except (DownloadCancelledException, _JobCancelled):
            await self._safe_send(
                event, f"已停止下载 {album_id}（已下载的图片保留在磁盘，可重新发起继续）"
            )
        except asyncio.CancelledError:
            logger.info(f"下载任务被取消: {album_id}")
            raise
        except Exception as exc:
            logger.error(f"下载任务异常: {traceback.format_exc()}")
            await self._safe_send(event, f"下载失败: {exc}")
        finally:
            self._active_jobs.pop(user_key, None)
            self._cancel_requests.discard(user_key)
            self._release_job(event)

    async def _download_and_send(
        self,
        event: AstrMessageEvent,
        album_id: str,
        pack: bool,
        chapter_range: Optional[Tuple[int, int]],
        quality: int,
        max_size: int,
        job: Optional[Dict[str, Any]] = None,
    ) -> List[Path]:
        user_id = event.get_sender_id()
        job = job or {}
        cancel_event: threading.Event = job.get("cancel") or threading.Event()
        reporter = _ProgressReporter(
            self, event, album_id, chapter_range, self.progress_interval
        )
        option = None
        result = None
        album = None
        failed_images = 0
        failed_photos = 0
        last_failure_reason = ""
        partial_snapshot: Optional[Tuple[Any, Any, int, int, int, str]] = None
        impls = self._jm_candidate_impls()
        for index, impl in enumerate(impls):
            if cancel_event.is_set():
                raise _JobCancelled()
            reporter.reset()
            option = await self._get_option_for_impl(user_id, impl)
            if option is None:
                if index + 1 < len(impls):
                    continue
                if partial_snapshot is not None:
                    (
                        album,
                        option,
                        failed_images,
                        failed_photos,
                        reporter.done_images,
                        last_failure_reason,
                    ) = partial_snapshot
                    break
                await self._safe_send(event, "无法创建下载配置，请检查 option_file 配置")
                return []

            control = None
            if DownloadControl is not None:
                control = DownloadControl()
                job["control"] = control
                if cancel_event.is_set():
                    control.cancel("用户主动停止")

            downloader_class = self._create_downloader(chapter_range, reporter, cancel_event)
            download_kwargs: Dict[str, Any] = {"downloader": downloader_class}
            if control is not None and _DOWNLOAD_ALBUM_HAS_CONTROL:
                download_kwargs["control"] = control
            if _DOWNLOAD_ALBUM_HAS_CHECK_EXCEPTION:
                # 关闭整本强失败：局部缺页时先走备用线路补采，实在拉不到的单张坏图跳过不废整本
                download_kwargs["check_exception"] = False

            job["stage"] = f"下载图片({impl})"
            try:
                result = await self._safe_call(download_album, album_id, option, **download_kwargs)
            except (DownloadCancelledException, _JobCancelled, asyncio.CancelledError):
                raise
            except Exception as exc:
                if cancel_event.is_set():
                    raise _JobCancelled()
                last_failure_reason = str(exc)[:180]
                if index + 1 < len(impls):
                    next_impl = impls[index + 1]
                    logger.warning(
                        f"本子 {album_id} 使用 {impl} 线路下载失败（{exc}），自动切换 {next_impl} 重试"
                    )
                    await self._safe_send(
                        event,
                        f"主线路（{impl}）拉取失败，正在自动切换备用线路（{next_impl}）重试…",
                    )
                    await asyncio.sleep(0.8)
                    continue
                if partial_snapshot is not None:
                    logger.warning(
                        f"本子 {album_id} 备用线路（{impl}）补采失败（{exc}），保留前序已下载内容继续打包"
                    )
                    (
                        album,
                        option,
                        failed_images,
                        failed_photos,
                        reporter.done_images,
                        last_failure_reason,
                    ) = partial_snapshot
                    break
                raise

            dler = None
            if isinstance(result, tuple) and len(result) == 2:
                album, dler = result[0], result[1]
            else:
                album = result
            failed_img_list = list(getattr(dler, "download_failed_image", []) or [])
            failed_photo_list = list(getattr(dler, "download_failed_photo", []) or [])
            failed_images = len(failed_img_list)
            failed_photos = len(failed_photo_list)
            for failed_entry in failed_photo_list + failed_img_list:
                if isinstance(failed_entry, tuple) and len(failed_entry) >= 2:
                    last_failure_reason = str(failed_entry[1])[:180]
                    break

            selected_now = self._select_photos(album, chapter_range) if (album is not None and len(album) > 0) else []
            if selected_now and failed_images == 0 and failed_photos == 0 and reporter.done_images == 0:
                # 兜底检测：某些旧版 jmcomic 或坏节点会静默返回 0 页而不抛异常，检查磁盘确实无图则视作本线路失败
                disk_files, _ = await asyncio.to_thread(self._collect_album_images, option, selected_now)
                if not disk_files:
                    failed_photos = len(selected_now)
                    last_failure_reason = "该线路未获取到任何图片（JM 节点可能返回了空章节数据）"

            if album is not None and len(album) > 0:
                partial_snapshot = (
                    album,
                    option,
                    failed_images,
                    failed_photos,
                    reporter.done_images,
                    last_failure_reason,
                )
            elif partial_snapshot is not None and index + 1 >= len(impls):
                (
                    album,
                    option,
                    failed_images,
                    failed_photos,
                    reporter.done_images,
                    last_failure_reason,
                ) = partial_snapshot
                break
            if (failed_images > 0 or failed_photos > 0) and index + 1 < len(impls):
                next_impl = impls[index + 1]
                logger.warning(
                    f"本子 {album_id} 在 {impl} 线路存在部分失败（缺章 {failed_photos} / 缺图 {failed_images}），"
                    f"切换 {next_impl} 补采缺失图片"
                )
                await self._safe_send(
                    event,
                    f"部分图片下载失败（缺图 {failed_images} / 缺章 {failed_photos}），"
                    f"正在用备用线路（{next_impl}）自动补采…",
                )
                await asyncio.sleep(0.8)
                continue
            break

        if option is None:
            await self._safe_send(event, "无法创建下载配置，请检查 option_file 配置")
            return []
        if album is None or len(album) == 0:
            await self._safe_send(event, "本子无章节，无法确定图片目录")
            return []
        if cancel_event.is_set():
            raise _JobCancelled()

        photos = self._select_photos(album, chapter_range)
        if not photos:
            await self._safe_send(
                event,
                f"本子 {album_id} 共 {len(album)} 章，所选章节范围超出限制",
            )
            return []

        image_files, dirs = await asyncio.to_thread(self._collect_album_images, option, photos)
        if not image_files:
            fallback = await asyncio.to_thread(self._fallback_album_dir, user_id, album_id)
            if fallback is not None:
                image_files = await asyncio.to_thread(self._iter_image_files, fallback)
                dirs = [fallback]
        if not image_files:
            if reporter.done_images > 0:
                await self._safe_send(
                    event,
                    "下载完成但没有找到图片，请开启 enable_jm_log 后检查自定义 option_file 的 dir_rule",
                )
            else:
                jm_ver = getattr(jmcomic, "__version__", "未知")
                reason_line = f"\n详情：{last_failure_reason}" if last_failure_reason else ""
                await self._safe_send(
                    event,
                    f"未能下载到任何图片（jmcomic={jm_ver}）。{reason_line}\n"
                    f"常见原因：JM 节点返回空章节数据或图床均不可达。\n"
                    f"建议：1) 在 AstrBot 环境中升级 jmcomic：pip install -U jmcomic；"
                    f"2) 检查/切换 jm_proxy 后重试；3) 开启 enable_jm_log 查看节点日志。",
                )
            return []
        if cancel_event.is_set():
            raise _JobCancelled()

        if failed_images > 0 or failed_photos > 0:
            await self._safe_send(
                event,
                f"提示：仍有少量资源多次重试下载失败（缺图 {failed_images} / 缺章 {failed_photos}），已跳过继续打包",
            )

        reporter.finish(
            f"图片准备完成（{max(reporter.done_images, len(image_files))} 页），正在整理文件…"
        )

        user_dir = self._user_base_dir(user_id, create=True)
        album_root = self._common_album_root(dirs, user_dir)
        logger.info(
            f"本子 {album_id}: 章节 {len(photos)}，图片 {len(image_files)}，目录 {album_root}"
        )

        cleanup_root = album_root if not chapter_range else None
        cleanup_targets: List[Path] = []
        if pack:
            reporter.finish(f"正在打包 ZIP（{len(image_files)} 张图片）…")
            if cancel_event.is_set():
                raise _JobCancelled()
            zip_base = (album_root or dirs[0]).parent
            zip_dirs = [album_root] if (album_root and not chapter_range) else dirs
            zip_path = self._zip_path(user_dir, album_id, chapter_range)
            count = await asyncio.to_thread(self._write_zip, zip_base, zip_dirs, zip_path)
            if count == 0:
                await self._safe_send(event, "下载完成但文件夹为空")
                return []
            if cancel_event.is_set():
                raise _JobCancelled()
            if await self._send_file(event, zip_path, f"本子 {album_id} 打包完成（{count} 张图片）："):
                self._mark_album_sent(album_id)
                cleanup_targets.append(zip_path)
                cleanup_targets.extend(self._cleanup_album_targets(cleanup_root, dirs, user_dir))
            return cleanup_targets

        cached, cacheable = self._pdf_output_path(user_id, album_id, chapter_range, quality, max_size)
        reporter.finish(f"正在生成 PDF（{len(image_files)} 张图片，质量={quality}）…")
        if cancel_event.is_set():
            raise _JobCancelled()
        pdf_path = await self._build_pdf(
            user_id, album_id, chapter_range, quality, max_size, image_files, job=job
        )
        if pdf_path is None:
            await self._safe_send(event, "PDF 生成失败，请查看日志")
            return []
        reporter.finish("PDF 已生成，正在发送…")

        sent_quality, sent_size = quality, max_size
        oversized_uncached: Optional[Path] = None
        if self._over_limit(pdf_path):
            fallback_quality = max(40, quality - 30)
            fallback_size = max_size or 1600
            if (fallback_quality, fallback_size) != (quality, max_size):
                logger.info(
                    f"PDF 超过 {self.max_file_size_mb} MB，尝试降级: "
                    f"quality={fallback_quality}, max-size={fallback_size}"
                )
                try:
                    alt_path = await self._build_pdf(
                        user_id,
                        album_id,
                        chapter_range,
                        fallback_quality,
                        fallback_size,
                        image_files,
                        job=job,
                    )
                except Exception as exc:
                    logger.warning(f"降级生成 PDF 失败: {exc}")
                    alt_path = None
                if alt_path is not None and not self._over_limit(alt_path):
                    if not cacheable and pdf_path != alt_path:
                        oversized_uncached = pdf_path
                    pdf_path = alt_path
                    sent_quality, sent_size = fallback_quality, fallback_size

        skipped_cnt = int(job.get("render_skipped", 0))
        skipped_note = f"，跳过 {skipped_cnt} 张损坏图片" if skipped_cnt > 0 else ""
        caption = (
            f"本子 {album_id} 下载完成，已转换为 PDF"
            f"（质量={sent_quality}{'，已自动降级' if sent_quality != quality else ''}{skipped_note}）："
        )
        if cancel_event.is_set():
            raise _JobCancelled()
        if oversized_uncached is not None:
            try:
                oversized_uncached.unlink(missing_ok=True)
            except OSError:
                pass
        if await self._send_file(event, pdf_path, caption):
            self._mark_album_sent(album_id)
            if not cacheable:
                cleanup_targets.append(pdf_path)
            cleanup_targets.extend(self._cleanup_album_targets(cleanup_root, dirs, user_dir))
        return cleanup_targets

    def _cleanup_album_targets(
        self, album_root: Optional[Path], dirs: List[Path], user_dir: Path
    ) -> List[Path]:
        if album_root is not None and self._is_within(album_root, user_dir):
            return [album_root]
        return [path for path in dirs if self._is_within(path, user_dir)]

    async def _delete_after_send(self, user_id: str, targets: List[Path]):
        if self.after_send_delay > 0:
            await asyncio.sleep(self.after_send_delay)
        user_dir = self._user_base_dir(user_id)
        await asyncio.to_thread(self._delete_paths_safely, user_dir, targets)

    def _delete_paths_safely(self, user_dir: Path, targets: List[Path]):
        for target in dict.fromkeys(targets):
            if not self._is_within(target, user_dir):
                logger.error(f"拒绝清理用户目录以外的路径: {target}")
                continue
            try:
                if target.is_dir():
                    shutil.rmtree(target)
                elif target.exists():
                    target.unlink()
                logger.info(f"已清理: {target}")
            except Exception as exc:
                logger.error(f"清理失败 {target}: {exc}")

    async def _cleanup_old_albums(self, user_id: str):
        if self.cleanup_mode != "count" or self.max_albums <= 0:
            return
        user_dir = self._user_base_dir(user_id)
        if not user_dir.is_dir():
            return
        exclude_dirs = {"pdfs", "cache", "pica"}
        try:
            album_dirs = [
                path
                for path in user_dir.iterdir()
                if path.is_dir() and path.name not in exclude_dirs
            ]
        except OSError as exc:
            logger.error(f"读取用户下载目录失败 {user_dir}: {exc}")
            return

        # 哔咔的本子放在 <用户>/pica/ 下，不能把整个 pica 目录当成一本算
        pica_root = user_dir / "pica"
        if pica_root.is_dir():
            try:
                album_dirs.extend(path for path in pica_root.iterdir() if path.is_dir())
            except OSError as exc:
                logger.warning(f"读取哔咔下载目录失败 {pica_root}: {exc}")
        album_dirs.sort(key=self._safe_mtime, reverse=True)
        targets = list(album_dirs[self.max_albums:])

        zip_files = sorted(
            (path for path in user_dir.glob("*.zip") if path.is_file()),
            key=self._safe_mtime,
            reverse=True,
        )
        targets.extend(zip_files[self.max_albums:])

        pdf_dir = user_dir / "pdfs"
        if pdf_dir.is_dir():
            pdf_files = sorted(
                (path for path in pdf_dir.glob("*.pdf") if path.is_file()),
                key=self._safe_mtime,
                reverse=True,
            )
            targets.extend(pdf_files[self.max_albums:])

        if targets:
            await asyncio.to_thread(self._delete_paths_safely, user_dir, targets)

    def _cleanup_expired(self, days: int, only_user_id: Optional[str] = None) -> int:
        """删除超过 N 天未修改的文件/文件夹，返回清理数量。指定 only_user_id 时只清理该用户目录。"""
        if days <= 0:
            return 0
        cutoff = time.time() - days * 86400
        removed = 0
        if only_user_id is not None:
            target_dir = self._user_base_dir(only_user_id)
            user_dirs = [target_dir] if target_dir.is_dir() else []
        else:
            try:
                user_dirs = [path for path in self.global_base_dir.iterdir() if path.is_dir()]
            except OSError as exc:
                logger.error(f"读取下载根目录失败 {self.global_base_dir}: {exc}")
                return 0

        for user_dir in user_dirs:
            if user_dir.name in {"cache", "covers"}:  # 缓存/封面由 pdf_cache_max、cover_keep_days 单独管理
                continue
            try:
                entries = list(user_dir.iterdir())
            except OSError as exc:
                logger.warning(f"读取用户目录失败 {user_dir}: {exc}")
                continue
            for target in entries:
                try:
                    if target.name == "cache":
                        continue
                    if target.name == "pica" and target.is_dir():
                        # 哔咔按单本清理：每个本子目录单独看 mtime
                        for album in target.iterdir():
                            try:
                                if album.stat().st_mtime >= cutoff:
                                    continue
                                if album.is_dir():
                                    shutil.rmtree(album)
                                else:
                                    album.unlink()
                                removed += 1
                            except OSError as exc:
                                logger.warning(f"清理过期哔咔文件失败 {album}: {exc}")
                        continue
                    if target.name == "pdfs" and target.is_dir():
                        for pdf in target.glob("*.pdf"):
                            if pdf.stat().st_mtime < cutoff:
                                pdf.unlink()
                                removed += 1
                        continue
                    if target.stat().st_mtime >= cutoff:
                        continue
                    if target.is_dir():
                        shutil.rmtree(target)
                    else:
                        target.unlink()
                    removed += 1
                except OSError as exc:
                    logger.warning(f"清理过期文件失败 {target}: {exc}")
        if removed:
            logger.info(f"已清理 {removed} 个超过 {days} 天的文件/目录")
        return removed

    # ------------------------------------------------------------------
    # 搜索 / 榜单 / 详情
    # ------------------------------------------------------------------
    async def _do_search(self, event: AstrMessageEvent, keyword: str, page: int):
        try:
            search_kwargs = {
                "search_query": keyword,
                "page": page,
                "main_tag": 0,
                "order_by": JmMagicConstants.ORDER_BY_LATEST,
                "time": JmMagicConstants.TIME_ALL,
                "category": JmMagicConstants.CATEGORY_ALL,
                "sub_category": None,
            }
            search_page, _opt, _client, _impl = await self._call_jm_with_fallback(
                event.get_sender_id(),
                "搜索",
                lambda client, _o: client.search(**search_kwargs),
                timeout=max(60, self.jm_timeout * 2),
            )
            content = search_page.content if hasattr(search_page, "content") else list(search_page or [])
            if not content:
                await self._safe_send(event, "没有找到相关本子")
                return
            page_count = getattr(search_page, "page_count", 1)
            lines = [f"搜索「{keyword}」结果（第{page}/{page_count}页）："]
            ids: List[str] = []
            for index, (album_id, info) in enumerate(content[:10], 1):
                title = info.get("name", "未知标题") if isinstance(info, dict) else str(info)
                ids.append(str(album_id))
                lines.append(f"{index}. ID: {album_id} | {title[:60]}")
            lines.append(f"共{getattr(search_page, 'total', len(content))}条")
            self._remember_ids(self._safe_user_dir(event.get_sender_id()), "jm", ids)
            lines.append("直接回「/jm 序号」下载，或「/jm d 序号」看详情")
            await self._safe_send(event, "\n".join(lines))
        except (asyncio.TimeoutError, TimeoutError):
            await self._safe_send(event, "搜索超时，请稍后重试（可在配置中调大 jm_timeout 或设置代理）")
        except Exception as exc:
            logger.error(traceback.format_exc())
            await self._safe_send(event, f"搜索失败: {exc}")

    async def _do_ranking(self, event: AstrMessageEvent, rank_type: str, page: int):
        try:
            def fetch_rank(client, _o):
                if rank_type == "month":
                    return client.month_ranking(page=page)
                if rank_type == "week":
                    return client.week_ranking(page=page)
                return client.day_ranking(page=page)

            result, _opt, _client, _impl = await self._call_jm_with_fallback(
                event.get_sender_id(),
                "排行榜",
                fetch_rank,
                timeout=max(60, self.jm_timeout * 2),
            )
            content = result.content if hasattr(result, "content") else list(result or [])
            if not content:
                await self._safe_send(event, "暂无数据")
                return
            lines = [f"{rank_type}榜 第{page}页："]
            ids: List[str] = []
            for index, (album_id, info) in enumerate(content[:10], 1):
                title = info.get("name", "未知标题") if isinstance(info, dict) else str(info)
                ids.append(str(album_id))
                lines.append(f"{index}. ID: {album_id} | {title[:60]}")
            lines.append(f"共{len(content)}条")
            self._remember_ids(self._safe_user_dir(event.get_sender_id()), "jm", ids)
            lines.append("直接回「/jm 序号」下载，或「/jm d 序号」看详情")
            await self._safe_send(event, "\n".join(lines))
        except (asyncio.TimeoutError, TimeoutError):
            await self._safe_send(event, "获取排行榜超时，请稍后重试")
        except Exception as exc:
            logger.error(traceback.format_exc())
            await self._safe_send(event, f"获取排行榜失败: {exc}")

    async def _do_detail(
        self,
        event: AstrMessageEvent,
        album_id: str,
        *,
        header: Optional[str] = None,
        prefetched: Optional[Tuple[Any, Any]] = None,
    ) -> bool:
        try:
            if prefetched is not None:
                album, client = prefetched
            else:
                album, _opt, client, _impl = await self._call_jm_with_fallback(
                    event.get_sender_id(),
                    f"详情({album_id})",
                    lambda c, _o: c.get_album_detail(album_id),
                    timeout=max(45, self.jm_timeout * 2),
                )

            lines: List[str] = []
            if header:
                lines.append(header)
            lines.extend(
                [
                    f"标题：{album.title}",
                    f"作者：{album.author}",
                    f"收藏数：{album.likes}",
                    f"章节数：{len(album)}",
                    f"标签：{'、'.join(album.tags) if album.tags else '无'}",
                ]
            )

            if len(album) > 0:
                lines.append("章节列表：")
                for index, photo in enumerate(album):
                    if index >= 10:
                        lines.append(f"  ... 还有 {len(album) - 10} 个章节")
                        break
                    lines.append(f"  {index + 1}. ID: {photo.photo_id} | {photo.name}")
            else:
                lines.append("该本子暂无章节")

            message_chain = [Plain("\n".join(lines))]
            if client is not None and hasattr(client, "download_album_cover"):
                try:
                    cover_filename = f"cover_{album_id}_{time.time_ns()}.jpg"
                    cover_path = self.cover_dir / cover_filename
                    await asyncio.wait_for(
                        self._run_sync(client.download_album_cover, album_id, str(cover_path)),
                        timeout=30,
                    )
                    if cover_path.exists() and cover_path.stat().st_size > 0:
                        if os.name != "nt":
                            cover_path.chmod(0o644)
                        message_chain.append(MsgImage.fromFileSystem(str(cover_path)))
                except Exception as exc:
                    logger.warning(f"下载封面失败: {exc}")

            await event.send(event.chain_result(message_chain))
            return True
        except (asyncio.TimeoutError, TimeoutError):
            await self._safe_send(event, f"获取本子 {album_id} 详情超时，请稍后重试")
            return False
        except MissingAlbumPhotoException as exc:
            logger.warning(f"本子 {album_id} 不存在或需要登录态: {exc}")
            await self._safe_send(
                event,
                f"获取详情失败：本子 {album_id} 不存在或仅登录可见（可在配置中确保 jm_client_impl=api 或填写 jm_cookies）",
            )
            return False
        except Exception as exc:
            logger.error(traceback.format_exc())
            await self._safe_send(event, f"获取详情失败: {exc}")
            return False

    # ------------------------------------------------------------------
    # 随机推荐
    # ------------------------------------------------------------------
    _RAND_PERIODS = {
        "day": "day",
        "today": "day",
        "日": "day",
        "今日": "day",
        "week": "week",
        "周": "week",
        "本周": "week",
        "这周": "week",
        "month": "month",
        "月": "month",
        "本月": "month",
        "这月": "month",
    }
    _RAND_LABELS = {"day": "今日榜", "week": "本周榜", "month": "本月榜"}

    @classmethod
    def _parse_rand_tokens(cls, tokens: List[str]) -> Tuple[str, str]:
        period = "day"
        rest = list(tokens)
        if rest:
            key = rest[0].strip().lower()
            if key in cls._RAND_PERIODS:
                period = cls._RAND_PERIODS[key]
                rest = rest[1:]
        keyword = " ".join(rest).strip()
        if len(keyword) > 40:
            raise ValueError("关键词太长了，控制在 40 个字以内")
        return period, keyword

    async def _do_rand(self, event: AstrMessageEvent, period: str, keyword: str):
        """从榜单（或搜索结果）随机挑一本没发过且详情可访问的本子，失效候选自动跳过。"""
        try:
            user_id = event.get_sender_id()
            pages_to_try = random.sample(range(1, 6), k=3)
            candidates: List[str] = []
            seen_candidates = set()
            last_client = None

            last_page_err: Optional[Exception] = None
            for page in pages_to_try:
                def fetch_page(client, _o, p=page):
                    if keyword:
                        return client.search(
                            search_query=keyword,
                            page=p,
                            main_tag=0,
                            order_by=JmMagicConstants.ORDER_BY_LATEST,
                            time=JmMagicConstants.TIME_ALL,
                            category=JmMagicConstants.CATEGORY_ALL,
                            sub_category=None,
                        )
                    if period == "month":
                        return client.month_ranking(page=p)
                    if period == "week":
                        return client.week_ranking(page=p)
                    return client.day_ranking(page=p)

                try:
                    result, _opt, client, _impl = await self._call_jm_with_fallback(
                        user_id,
                        "随机榜单",
                        fetch_page,
                        timeout=max(60, self.jm_timeout * 2),
                    )
                except Exception as exc:
                    last_page_err = exc
                    if candidates:
                        logger.warning(f"/jm rand 翻页 {page} 失败，改用已收集的 {len(candidates)} 个候选: {exc}")
                        break
                    logger.warning(f"/jm rand 抓取第 {page} 页失败，尝试其他页: {exc}")
                    continue
                last_client = client
                content = result.content if hasattr(result, "content") else list(result or [])
                for item in content:
                    cid = str(item[0])
                    if cid.isdigit() and cid not in self._sent_albums and cid not in seen_candidates:
                        seen_candidates.add(cid)
                        candidates.append(cid)
                if len(candidates) >= 8:
                    break

            if not candidates:
                if last_page_err is not None and last_client is None:
                    raise last_page_err
                await self._safe_send(
                    event, "这批都推荐过了，等会儿再试；也可以换个关键词：/jm rand 关键词"
                )
                return

            random.shuffle(candidates)
            label = f"「{keyword}」" if keyword else self._RAND_LABELS.get(period, "今日榜")

            # 若客户端支持 get_album_detail，先做多候选预校验：坏本子/需登录本子自动跳过，绝不报错中断
            if last_client is not None and hasattr(last_client, "get_album_detail"):
                max_probes = min(6, len(candidates))
                last_err: Optional[Exception] = None
                for picked in candidates[:max_probes]:
                    try:
                        album, _opt, detail_client, _impl = await self._call_jm_with_fallback(
                            user_id,
                            f"随机详情({picked})",
                            lambda c, _o, aid=picked: c.get_album_detail(aid),
                            timeout=max(45, self.jm_timeout * 2),
                        )
                    except Exception as exc:
                        last_err = exc
                        logger.warning(f"/jm rand 候选 {picked} 不可用，自动跳过: {exc}")
                        continue
                    self._remember_ids(self._safe_user_dir(user_id), "jm", [picked])
                    header = (
                        f"随机推荐（{label}）：本子 {picked}\n"
                        f"直接回「/jm 1」下载这本\n"
                        f"──────────"
                    )
                    ok = await self._do_detail(
                        event, picked, header=header, prefetched=(album, detail_client)
                    )
                    if ok is not False:
                        self._mark_album_sent(picked)
                    return

                await self._safe_send(
                    event,
                    f"连续尝试了 {max_probes} 本候选都无法拉取详情（最后错误：{last_err}），请检查网络/代理或稍后再试",
                )
                return

            # 兼容精简单测桩客户端（未提供 get_album_detail）
            picked = candidates[0]
            self._remember_ids(self._safe_user_dir(user_id), "jm", [picked])
            await self._safe_send(
                event,
                f"随机推荐（{label}）：本子 {picked}，详情如下\n"
                f"直接回「/jm 1」下载这本",
            )
            ok = await self._do_detail(event, picked)
            if ok is not False:
                self._mark_album_sent(picked)
        except (asyncio.TimeoutError, TimeoutError):
            await self._safe_send(event, "获取随机推荐超时，请稍后重试")
        except Exception as exc:
            logger.error(traceback.format_exc())
            await self._safe_send(event, f"随机推荐失败: {exc}")

    # ------------------------------------------------------------------
    # 定期维护
    # ------------------------------------------------------------------
    async def _maintenance_loop(self):
        while True:
            try:
                if self.cover_keep_days > 0 and self.cover_dir.is_dir():
                    cutoff = datetime.now() - timedelta(days=self.cover_keep_days)
                    for file in self.cover_dir.glob("*.jpg"):
                        try:
                            if datetime.fromtimestamp(file.stat().st_mtime) < cutoff:
                                file.unlink()
                                logger.debug(f"已删除过期封面: {file}")
                        except OSError as exc:
                            logger.debug(f"清理封面 {file} 失败: {exc}")
                if self.auto_cleanup_days > 0:
                    await asyncio.to_thread(self._cleanup_expired, self.auto_cleanup_days)
                if self.pdf_cache_max > 0:
                    await asyncio.to_thread(self._prune_pdf_cache)
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                logger.error(f"维护任务出错: {exc}")
            await asyncio.sleep(3600)

    # ------------------------------------------------------------------
    # 命令解析
    # ------------------------------------------------------------------
    @staticmethod
    def _parse_album_command(
        args: List[str], cmd_prefix_len: int
    ) -> Tuple[str, Optional[Tuple[int, int]], Dict[str, str]]:
        if len(args) <= cmd_prefix_len:
            raise ValueError("缺少本子ID，例如：/jm 123")
        album_id = args[cmd_prefix_len]
        if not album_id.isdigit():
            raise ValueError(f"本子ID必须是数字：{album_id}")

        start = end = None
        extra: Dict[str, str] = {}
        index = cmd_prefix_len + 1
        while index < len(args):
            arg = args[index]
            if arg.startswith("--"):
                body = arg[2:]
                if not body:
                    raise ValueError("参数格式错误，应形如 --quality=80")
                if "=" in body:
                    key, value = body.split("=", 1)
                elif index + 1 < len(args) and not args[index + 1].startswith("--"):
                    key, value = body, args[index + 1]
                    index += 1
                else:
                    raise ValueError(f"--{body} 缺少取值")
                key = key.strip().lower()
                if key not in {"quality", "max-size"}:
                    raise ValueError(f"未知参数 --{key}，可用参数：--quality、--max-size")
                if not value.strip():
                    raise ValueError(f"--{key} 缺少取值")
                extra[key] = value.strip()
            elif "-" in arg:
                if start is not None:
                    raise ValueError("重复指定章节范围，只能给一个范围或单个章节")
                parts = arg.split("-")
                if len(parts) == 2 and all(part.isdigit() for part in parts):
                    start, end = int(parts[0]), int(parts[1])
                else:
                    raise ValueError(f"无法识别的范围：{arg}，示例：1-5 或 3")
                if start < 1 or end < start:
                    raise ValueError("范围无效：起始章节需 ≥1，且结束章节不小于起始章节")
            elif arg.isdigit():
                if start is not None:
                    raise ValueError("重复指定章节范围，只能给一个范围或单个章节")
                start = end = int(arg)
                if start < 1:
                    raise ValueError("章节序号必须大于 0")
            else:
                raise ValueError(f"无法识别的参数：{arg}")
            index += 1
        return album_id, ((start, end) if start is not None else None), extra

    @staticmethod
    def _parse_int(value: Any, name: str, minimum: int, maximum: int) -> int:
        try:
            number = int(str(value).strip())
        except (TypeError, ValueError):
            raise ValueError(f"--{name} 需要整数，当前：{value}")
        if number < minimum or number > maximum:
            raise ValueError(f"--{name} 需在 {minimum}-{maximum} 之间，当前：{number}")
        return number

    @staticmethod
    def _parse_keyword_args(message_str: str) -> Tuple[str, int]:
        tokens = message_str.strip().split()[1:]
        return JmComicPlugin._parse_keyword_tokens(tokens)

    @staticmethod
    def _parse_ranking_args(message_str: str) -> Tuple[str, int]:
        tokens = message_str.strip().split()[1:]
        return JmComicPlugin._parse_ranking_tokens(tokens)

    # ------------------------------------------------------------------
    # 命令
    # ------------------------------------------------------------------
    _SUBCOMMANDS = {
        "download": "download",
        "下载": "download",
        "下": "download",
        "dl": "download",
        "get": "download",
        "pdf": "download",
        "zip": "zip",
        "打包": "zip",
        "压缩": "zip",
        "包": "zip",
        "z": "zip",
        "search": "search",
        "搜": "search",
        "搜索": "search",
        "找": "search",
        "find": "search",
        "s": "search",
        "rank": "rank",
        "排行": "rank",
        "榜": "rank",
        "榜单": "rank",
        "top": "rank",
        "ranking": "rank",
        "r": "rank",
        "detail": "detail",
        "详情": "detail",
        "信息": "detail",
        "info": "detail",
        "d": "detail",
        "rand": "rand",
        "roll": "rand",
        "盲盒": "rand",
        "random": "rand",
        "随机": "rand",
        "推荐": "rand",
        "stop": "stop",
        "停止": "stop",
        "取消": "stop",
        "停": "stop",
        "cancel": "stop",
        "clean": "clean",
        "清理": "clean",
        "清除": "clean",
        "clear": "clean",
        "status": "status",
        "状态": "status",
        "诊断": "status",
        "check": "status",
        "help": "help",
        "帮助": "help",
        "说明": "help",
        "h": "help",
        "?": "help",
    }

    @classmethod
    def _split_subcommand(cls, message_str: str) -> Tuple[str, List[str]]:
        """把 /jm 之后的文本拆成 (子命令, 参数)。兼容平台剥掉命令前缀的情况。"""
        tokens = message_str.strip().split()
        if not tokens:
            return "help", []
        head = tokens[0].lstrip("/#!").lower()
        if head.startswith("jm"):
            tokens = tokens[1:]
        if not tokens:
            return "help", []
        sub = cls._SUBCOMMANDS.get(tokens[0].lower())
        if sub:
            return sub, tokens[1:]
        if tokens[0].isdigit():
            return "download", tokens
        # 既不是子命令也不是 ID，就当成搜索关键词
        return "search", tokens

    @staticmethod
    def _parse_keyword_tokens(tokens: List[str]) -> Tuple[str, int]:
        if not tokens:
            raise ValueError("请提供搜索关键词，例如：/jm s 关键词")
        page = 1
        if len(tokens) >= 2 and tokens[-1].isdigit():
            candidate = int(tokens[-1])
            if 1 <= candidate <= 100:
                page = candidate
                tokens = tokens[:-1]
        keyword = " ".join(tokens).strip()
        if not keyword:
            raise ValueError("请提供搜索关键词，例如：/jm s 关键词")
        return keyword, page

    @staticmethod
    def _parse_ranking_tokens(tokens: List[str]) -> Tuple[str, int]:
        rank_type = "month"
        page = 1
        for token in tokens:
            lowered = token.lower()
            if lowered in {"week", "month", "day"}:
                rank_type = lowered
            elif token.isdigit():
                page = int(token)
            else:
                raise ValueError(f"无法识别的参数：{token}，可用：week、month、day、页码")
        if page < 1 or page > 100:
            raise ValueError("页码需在 1-100 之间")
        return rank_type, page

    async def _accept_download(self, event: AstrMessageEvent, args: List[str], pack: bool):
        denied = self._check_access(event)
        if denied:
            return [event.plain_result(denied)]
        if not pack and not PDF_AVAILABLE:
            return [event.plain_result("PDF 库未安装，请先执行：pip install img2pdf Pillow")]
        try:
            album_id, chapter_range, extra = self._parse_album_command(args, 0)
            alias = self._resolve_alias(self._safe_user_dir(event.get_sender_id()), "jm", album_id)
            if alias:
                album_id = alias
            if pack and extra:
                raise ValueError("/jm zip 不支持 --quality/--max-size，打包始终使用原图")
            quality = self._parse_int(
                extra.get("quality", self.default_pdf_quality), "quality", 1, 100
            )
            max_size = self._parse_int(extra.get("max-size", 0), "max-size", 0, 10000)
        except ValueError as exc:
            return [event.plain_result(str(exc))]

        rejected = self._reserve_job(event)
        if rejected:
            return [event.plain_result(rejected)]

        action = "打包" if pack else "下载"
        if chapter_range:
            head = f"{action} {album_id} 第{chapter_range[0]}~{chapter_range[1]}章"
        else:
            head = f"{action} {album_id}"
        if not pack:
            head += f"（质量={quality}）"
        self._start_task(
            self._download_album_task, event, album_id, pack, chapter_range, quality, max_size
        )
        return [event.plain_result(f"{head}，正在解析本子…\n发送「/jm stop」可停止")]

    async def _accept_search(self, event: AstrMessageEvent, args: List[str]):
        denied = self._check_access(event)
        if denied:
            return [event.plain_result(denied)]
        try:
            keyword, page = self._parse_keyword_tokens(args)
        except ValueError as exc:
            return [event.plain_result(str(exc))]
        self._start_task(self._do_search, event, keyword, page)
        return [event.plain_result(f"正在搜索「{keyword}」…")]

    async def _accept_ranking(self, event: AstrMessageEvent, args: List[str]):
        denied = self._check_access(event)
        if denied:
            return [event.plain_result(denied)]
        try:
            rank_type, page = self._parse_ranking_tokens(args)
        except ValueError as exc:
            return [event.plain_result(str(exc))]
        self._start_task(self._do_ranking, event, rank_type, page)
        return [event.plain_result(f"正在获取 {rank_type} 榜第 {page} 页…")]

    async def _accept_detail(self, event: AstrMessageEvent, args: List[str]):
        denied = self._check_access(event)
        if denied:
            return [event.plain_result(denied)]
        if not args:
            return [event.plain_result("请提供本子ID或列表序号，例如：/jm d 123")]
        album_id = args[0]
        alias = self._resolve_alias(self._safe_user_dir(event.get_sender_id()), "jm", album_id)
        if alias:
            album_id = alias
        if not album_id.isdigit():
            return [event.plain_result(f"本子ID必须是数字：{album_id}")]
        self._start_task(self._do_detail, event, album_id)
        return [event.plain_result(f"正在获取本子 {album_id} 详情…")]

    async def _accept_rand(self, event: AstrMessageEvent, args: List[str]):
        denied = self._check_access(event)
        if denied:
            return [event.plain_result(denied)]
        try:
            period, keyword = self._parse_rand_tokens(args)
        except ValueError as exc:
            return [event.plain_result(str(exc))]
        self._start_task(self._do_rand, event, period, keyword)
        label = f"「{keyword}」" if keyword else self._RAND_LABELS.get(period, "今日榜")
        return [event.plain_result(f"正在从{label}随机挑选可用本子…")]

    async def _accept_stop(self, event: AstrMessageEvent, args: List[str]):
        denied = self._check_access(event)
        if denied:
            return [event.plain_result(denied)]
        user_key = self._safe_user_dir(event.get_sender_id())
        job = self._active_jobs.get(user_key)
        if job is None:
            if self._user_jobs.get(user_key, 0) > 0:
                self._cancel_requests.add(user_key)
                return [event.plain_result("已取消排队中的下载任务")]
            return [event.plain_result("当前没有进行中的下载任务")]
        job["cancel"].set()
        control = job.get("control")
        if control is not None:
            try:
                control.cancel("用户主动停止")
            except Exception as exc:  # pragma: no cover
                logger.warning(f"取消下载失败: {exc}")
        return [
            event.plain_result(
                f"已请求停止本子 {job.get('album_id')}，正在中断…（已下载的图片会保留）"
            )
        ]

    async def _accept_clean(self, event: AstrMessageEvent, args: List[str]):
        denied = self._check_access(event)
        if denied:
            return [event.plain_result(denied)]
        days = self.auto_cleanup_days or 7
        is_admin_fn = getattr(event, "is_admin", None)
        is_admin = bool(is_admin_fn()) if callable(is_admin_fn) else False
        only_user = None if is_admin else event.get_sender_id()
        removed = await asyncio.to_thread(self._cleanup_expired, days, only_user)
        scope = "所有用户" if is_admin else "你的"
        return [event.plain_result(f"已清理{scope} {removed} 个超过 {days} 天未使用的文件/目录")]

    async def _accept_status(self, event: AstrMessageEvent, args: List[str]):
        denied = self._check_access(event)
        if denied:
            return [event.plain_result(denied)]
        free_mb = self._free_space_mb()
        free_text = f"{free_mb:.0f} MB" if free_mb is not None else "未知"
        pdf_cnt = len(list(self.pdf_cache_dir.glob("*.pdf"))) if self.pdf_cache_dir.is_dir() else 0
        jm_sent = sum(1 for k in self._sent_albums if k.isdigit())
        pica_sent = sum(1 for k in self._sent_albums if k.lower().startswith("pica_"))
        mode_text = f"仅私聊" if self.private_only else "私聊+群聊"
        user_wl = f"{len(self.allowed_users)} 人" if self.allowed_users else "不限"
        pica_channel = self._pica_str("pica_channel") or "2"
        jm_proxy_label = (
            "强制直连"
            if self.jm_proxy.lower() in {"direct", "none", "off", "直连"}
            else ("已配置" if self.jm_proxy else "跟随系统/直连")
        )
        jm_ver = getattr(jmcomic, "__version__", "未知")
        lines = [
            f"【JM & 哔咔插件状态 v{VERSION}】",
            f"访问模式：{mode_text}（用户白名单：{user_wl}）",
            f"JM 线路：主={self.jm_client_impl}，自动切换={'开' if self.jm_fallback_client else '关'}，超时={self.jm_timeout}s，重试={self.jm_retry_times}次 | jmcomic={jm_ver}",
            f"JM 代理：{jm_proxy_label} | 自定义 option_file：{'已启用' if self.option_file else '未启用'}",
            f"哔咔状态：{'已配置' if self._pica_configured() else '未配置'} | 默认通道={pica_channel} | 代理={'已配置' if self._pica_str('pica_proxy') else '直连'}",
            f"磁盘剩余：{free_text} | PDF 缓存：{pdf_cnt}/{self.pdf_cache_max}",
            f"去重记录：JM {jm_sent} 本 / 哔咔 {pica_sent} 本 | 进行中任务：{self._running_downloads}/{self.max_concurrent}",
        ]
        return [event.plain_result("\n".join(lines))]

    @staticmethod
    def _help_text() -> str:
        return (
            "【禁漫 / JMComic】按常用程度排：\n"
            "\n"
            "/jm 123              下载本子 123，自动转 PDF\n"
            "/jm rand             随机推荐一本（自动跳过失效与发过的）\n"
            "/jm 关键词            直接搜索，等于 /jm s\n"
            "/jm 123 1-5          只下第 1~5 章\n"
            "\n"
            "可选参数：\n"
            "  --quality=60       清晰度 1-100，默认 85，越小文件越小\n"
            "  --max-size=1600    图片最长边，0 = 不缩放\n"
            "/jm z 123            打包成 ZIP\n"
            "/jm stop             停止下载\n"
            "/jm r week           排行榜：day / week / month\n"
            "/jm d 123            只看详情，不下载（也支持列表序号）\n"
            "/jm status           查看线路、代理、缓存与磁盘状态\n"
            "/jm clean            立即清理过期文件\n"
            "/jm help             这条说明\n"
            "\n"
            "不想记 ID：搜完/看完榜单后直接回「/jm 序号」下载或「/jm d 序号」看详情，\n"
            "比如列表里第 3 本，就发 /jm 3（序号 30 分钟内有效）。\n"
            "\n"
            "中文子命令也认：下载、搜索、排行、详情、随机、停止、清理、状态、帮助。\n"
            "哔咔漫画用 /pica，需先在配置里填 pica_account / pica_password。\n"
        )

    @filter.command("jm")
    async def command_jm(self, event: AstrMessageEvent):
        sub, args = self._split_subcommand(event.message_str)
        if sub == "download":
            results = await self._accept_download(event, args, pack=False)
        elif sub == "zip":
            results = await self._accept_download(event, args, pack=True)
        elif sub == "search":
            results = await self._accept_search(event, args)
        elif sub == "rank":
            results = await self._accept_ranking(event, args)
        elif sub == "detail":
            results = await self._accept_detail(event, args)
        elif sub == "rand":
            results = await self._accept_rand(event, args)
        elif sub == "stop":
            results = await self._accept_stop(event, args)
        elif sub == "clean":
            results = await self._accept_clean(event, args)
        elif sub == "status":
            results = await self._accept_status(event, args)
        else:
            denied = self._check_access(event)
            results = [event.plain_result(denied or self._help_text())]
        self._stop_event(event)
        for result in results:
            yield result

    @filter.command("jmz")
    async def command_jmz(self, event: AstrMessageEvent):
        tokens = event.message_str.strip().split()
        if tokens and tokens[0].lstrip("/#!").lower().startswith("jmz"):
            tokens = tokens[1:]
        results = await self._accept_download(event, tokens, pack=True)
        self._stop_event(event)
        for result in results:
            yield result

    @filter.command("jms")
    async def command_jms(self, event: AstrMessageEvent):
        tokens = event.message_str.strip().split()
        if tokens and tokens[0].lstrip("/#!").lower().startswith("jms"):
            tokens = tokens[1:]
        results = await self._accept_search(event, tokens)
        self._stop_event(event)
        for result in results:
            yield result

    @filter.command("jmr")
    async def command_jmr(self, event: AstrMessageEvent):
        tokens = event.message_str.strip().split()
        if tokens and tokens[0].lstrip("/#!").lower().startswith("jmr"):
            tokens = tokens[1:]
        results = await self._accept_ranking(event, tokens)
        self._stop_event(event)
        for result in results:
            yield result

    @filter.command("pica")
    async def command_pica(self, event: AstrMessageEvent):
        results = await self._accept_pica_entry(event)
        self._stop_event(event)
        for result in results:
            yield result

    @filter.command("bika")
    async def command_bika(self, event: AstrMessageEvent):
        results = await self._accept_pica_entry(event)
        self._stop_event(event)
        for result in results:
            yield result

    async def terminate(self):
        tasks = list(self._background_tasks)
        for task in tasks:
            task.cancel()
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)
        for job in list(self._active_jobs.values()):
            control = job.get("control")
            if control is not None:
                try:
                    control.cancel("插件卸载")
                except Exception:
                    pass
        self._active_jobs.clear()
        self._cancel_requests.clear()
        self._album_locks.clear()
        await self._pica_terminate()
        logger.info("禁漫/哔咔插件已卸载")
