#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""最小自测：不依赖 AstrBot / jmcomic 安装，用桩模块验证纯逻辑。

运行：python tests/test_core.py
"""

import io
import sys
import types
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


# ----------------------------------------------------------------------
# 桩模块
# ----------------------------------------------------------------------
class _Star:
    def __init__(self, context=None):
        self.context = context


class _Plain:
    def __init__(self, text=""):
        self.text = text


class _File:
    def __init__(self, file="", name=""):
        self.file = file
        self.name = name


class _Image:
    @staticmethod
    def fromFileSystem(path):
        return path


class _Filter:
    @staticmethod
    def command(*args, **kwargs):
        def decorator(func):
            return func

        return decorator


def _install_stubs():
    astrbot = types.ModuleType("astrbot")
    api = types.ModuleType("astrbot.api")
    import logging

    api.logger = logging.getLogger("test")

    event = types.ModuleType("astrbot.api.event")
    event.AstrMessageEvent = object
    event.filter = _Filter()

    components = types.ModuleType("astrbot.api.message_components")
    components.Plain = _Plain
    components.File = _File
    components.Image = _Image

    star = types.ModuleType("astrbot.api.star")
    star.Context = object
    star.Star = _Star
    star.register = lambda *a, **k: (lambda cls: cls)

    jm = types.ModuleType("jmcomic")
    jm.JmAlbumDetail = object
    jm.JmModuleConfig = types.SimpleNamespace(
        disable_jm_log=lambda: None,
        get_html_domain=lambda: "example.com",
        DEFAULT_PROXIES={},
    )
    jm.JmOption = types.SimpleNamespace(default=staticmethod(lambda: None))
    jm.JmcomicException = type("JmcomicException", (Exception,), {})
    jm.MissingAlbumPhotoException = type("MissingAlbumPhotoException", (Exception,), {})
    jm.RequestRetryAllFailException = type("RequestRetryAllFailException", (Exception,), {})
    jm.DirRule = object
    jm.JmMagicConstants = types.SimpleNamespace(
        ORDER_BY_LATEST="latest", TIME_ALL="all", CATEGORY_ALL="all"
    )
    jm.create_option_by_file = lambda path: None
    jm.download_album = lambda *a, **k: None

    jm_downloader = types.ModuleType("jmcomic.jm_downloader")
    jm_downloader.JmDownloader = object
    jm.jm_downloader = jm_downloader

    fake = types.ModuleType("img2pdf")
    fake.LAST_PATHS = []

    def _convert(*images, outputstream=None, **kwargs):
        paths = []
        for item in images:
            if isinstance(item, (list, tuple)):
                paths.extend(str(entry) for entry in item)
            else:
                paths.append(str(item))
        fake.LAST_PATHS = paths
        payload = b"%PDF-1.3 fake\n" + b"\n".join(Path(p).name.encode() for p in paths)
        payload += b"\n" + b"#" * 300
        outputstream.write(payload)
        return payload

    fake.convert = _convert

    modules = {
        "astrbot": astrbot,
        "astrbot.api": api,
        "astrbot.api.event": event,
        "astrbot.api.message_components": components,
        "astrbot.api.star": star,
        "jmcomic": jm,
        "jmcomic.jm_downloader": jm_downloader,
        "img2pdf": fake,
    }
    sys.modules.update(modules)
    return fake


fake_img2pdf = _install_stubs()

from PIL import Image  # noqa: E402

import main as plugin_module  # noqa: E402


def build_plugin(tmp_path: Path) -> "plugin_module.JmComicPlugin":
    return plugin_module.JmComicPlugin(
        context=None,
        config={
            "download_dir": str(tmp_path / "downloads"),
            "max_concurrent": 1,
            "cooldown_seconds": 0,
            "max_file_size_mb": 90,
            "pdf_cache_max": 3,
        },
    )


def test_natural_sort(tmp_path: Path):
    plugin = build_plugin(tmp_path)
    names = ["10.jpg", "2.jpg", "1.jpg", "20.jpg"]
    files = sorted((tmp_path / name for name in names), key=plugin._natural_key)
    assert [f.name for f in files] == ["1.jpg", "2.jpg", "10.jpg", "20.jpg"], files


def test_parse_album_command(tmp_path: Path):
    plugin = build_plugin(tmp_path)
    parse = plugin._parse_album_command

    album_id, chapter_range, extra = parse(["/jm", "download", "123"], 2)
    assert (album_id, chapter_range, extra) == ("123", None, {})

    album_id, chapter_range, extra = parse(
        ["/jm", "download", "123", "1-5", "--quality=70", "--max-size", "1600"], 2
    )
    assert album_id == "123"
    assert chapter_range == (1, 5)
    assert extra == {"quality": "70", "max-size": "1600"}

    assert parse(["/jmz", "42", "3"], 1)[1] == (3, 3)

    for bad in (
        ["/jm", "download"],
        ["/jm", "download", "abc"],
        ["/jm", "download", "1", "0-3"],
        ["/jm", "download", "1", "5-2"],
        ["/jm", "download", "1", "1-x"],
        ["/jm", "download", "1", "--quality"],
        ["/jm", "download", "1", "--unknown=1"],
        ["/jm", "download", "1", "1", "2"],
    ):
        try:
            parse(bad, 2)
        except ValueError:
            continue
        raise AssertionError(f"应当拒绝: {bad}")


def test_parse_int(_tmp_path: Path):
    parse_int = plugin_module.JmComicPlugin._parse_int
    assert parse_int("80", "quality", 1, 100) == 80
    for bad in ("abc", "0", "101", ""):
        try:
            parse_int(bad, "quality", 1, 100)
        except ValueError:
            continue
        raise AssertionError(f"应当拒绝: {bad}")


def test_parse_keyword_and_ranking(_tmp_path: Path):
    keyword, page = plugin_module.JmComicPlugin._parse_keyword_args("/jms 巨乳 人妻 2")
    assert (keyword, page) == ("巨乳 人妻", 2)

    keyword, page = plugin_module.JmComicPlugin._parse_keyword_args("/jms 单行关键词")
    assert (keyword, page) == ("单行关键词", 1)

    assert plugin_module.JmComicPlugin._parse_ranking_args("/jmr 2") == ("month", 2)
    assert plugin_module.JmComicPlugin._parse_ranking_args("/jmr week 2") == ("week", 2)
    assert plugin_module.JmComicPlugin._parse_ranking_args("/jmr 2 day") == ("day", 2)

    for bad in ("/jmr week 0", "/jmr week 101", "/jmr foo"):
        try:
            plugin_module.JmComicPlugin._parse_ranking_args(bad)
        except ValueError:
            continue
        raise AssertionError(f"应当拒绝: {bad}")


def test_pdf_paths(tmp_path: Path):
    plugin = build_plugin(tmp_path)
    cached, cacheable = plugin._pdf_output_path("u1", "123", (1, 5), 80, 1600)
    assert cacheable
    assert cached.parent == plugin.pdf_cache_dir
    assert cached.name == "123_1-5_q80_s1600.pdf"

    plugin.pdf_cache_max = 0
    uncached, cacheable = plugin._pdf_output_path("u1", "123", None, 80, 0)
    assert not cacheable
    assert uncached.parent == plugin._user_base_dir("u1") / "pdfs"


def test_album_locks_are_reused_without_unbounded_growth(tmp_path: Path):
    plugin = build_plugin(tmp_path)
    first = plugin._get_album_lock("same-cache-key")
    assert plugin._get_album_lock("same-cache-key") is first
    # 释放引用后，弱引用锁表允许长期运行时回收历史 key。
    del first
    import gc

    gc.collect()
    assert "same-cache-key" not in plugin._album_locks


def test_common_album_root(tmp_path: Path):
    plugin = build_plugin(tmp_path)
    user_dir = plugin._user_base_dir("u1", create=True)
    assert plugin._common_album_root([user_dir], user_dir) is None
    album = user_dir / "123"
    chapter_one = album / "001"
    chapter_two = album / "002"
    chapter_one.mkdir(parents=True)
    chapter_two.mkdir(parents=True)
    assert plugin._common_album_root([chapter_one, chapter_two], user_dir) == album
    assert plugin._common_album_root([chapter_one], user_dir) == chapter_one
    outside = tmp_path / "outside"
    outside.mkdir()
    assert plugin._common_album_root([outside], user_dir) is None


class _FakeOption:
    def __init__(self, mapping):
        self.mapping = mapping

    def decide_image_save_dir(self, photo):
        return str(self.mapping[photo])


def test_collect_images_follows_chapter_order(tmp_path: Path):
    plugin = build_plugin(tmp_path)
    user_dir = plugin._user_base_dir("u1", create=True)
    chapter_one = user_dir / "123" / "001"
    chapter_two = user_dir / "123" / "002"
    chapter_one.mkdir(parents=True)
    chapter_two.mkdir(parents=True)
    for name in ("1.jpg", "10.jpg", "2.jpg"):
        (chapter_two / name).write_bytes(b"x")
    (chapter_one / "1.jpg").write_bytes(b"x")
    (chapter_one / "3.jpg").write_bytes(b"x")
    (chapter_one / "note.txt").write_text("x")

    photos = ["p1", "p2"]
    option = _FakeOption({"p1": chapter_one, "p2": chapter_two})
    files, dirs = plugin._collect_album_images(option, photos)
    assert dirs == [chapter_one, chapter_two]
    assert [f.name for f in files] == ["1.jpg", "3.jpg", "1.jpg", "2.jpg", "10.jpg"]
    assert files[0].parent == chapter_one


def test_fallback_is_conservative(tmp_path: Path):
    plugin = build_plugin(tmp_path)
    user_dir = plugin._user_base_dir("u1", create=True)

    single = user_dir / "album_777"
    single.mkdir()
    (single / "1.jpg").write_bytes(b"x")
    assert plugin._fallback_album_dir("u1", "777") == single.resolve()

    second = user_dir / "777_copy"
    second.mkdir()
    (second / "1.jpg").write_bytes(b"x")
    assert plugin._fallback_album_dir("u1", "777") is None


def test_flatten_alpha(tmp_path: Path):
    plugin = build_plugin(tmp_path)
    rgba = Image.new("RGBA", (2, 2), (0, 0, 0, 0))
    flattened = plugin._flatten_for_pdf(rgba)
    assert flattened.mode == "RGB"
    assert flattened.getpixel((0, 0)) == (255, 255, 255)


def test_render_pdf_order_and_resize(tmp_path: Path):
    plugin = build_plugin(tmp_path)
    source = tmp_path / "images"
    source.mkdir()
    for name, size in (("1.jpg", (40, 30)), ("2.png", (400, 200)), ("10.jpg", (30, 40))):
        Image.new("RGB", size, (120, 30, 200)).save(source / name)

    files = sorted(source.iterdir(), key=plugin._natural_key)
    output = tmp_path / "out.pdf"
    ok, error = plugin._render_pdf(files, output, quality=80, max_size=100)
    assert ok, error
    assert output.read_bytes().startswith(b"%PDF")
    assert [Path(p).name for p in fake_img2pdf.LAST_PATHS] == ["00000.jpg", "00001.jpg", "00002.jpg"]
    assert len(fake_img2pdf.LAST_PATHS) == 3


def test_write_zip(tmp_path: Path):
    plugin = build_plugin(tmp_path)
    album = tmp_path / "downloads" / "u1" / "123"
    chapter = album / "001"
    chapter.mkdir(parents=True)
    for name in ("1.jpg", "10.jpg", "2.jpg"):
        (chapter / name).write_bytes(b"x")
    (chapter / "note.txt").write_text("x")

    zip_path = album.parent / "123.zip"
    count = plugin._write_zip(album.parent, [album], zip_path)
    assert count == 3
    with zipfile.ZipFile(zip_path) as archive:
        names = archive.namelist()
    assert names == ["123/001/1.jpg", "123/001/2.jpg", "123/001/10.jpg"], names


def test_delete_refuses_outside(tmp_path: Path):
    plugin = build_plugin(tmp_path)
    user_dir = plugin._user_base_dir("u1", create=True)
    outside = tmp_path / "outside.txt"
    outside.write_text("keep")
    inside = user_dir / "123"
    inside.mkdir()
    plugin._delete_paths_safely(user_dir, [outside, inside])
    assert outside.exists()
    assert not inside.exists()


def test_rand_parsing_and_history(_tmp_path: Path):
    split = plugin_module.JmComicPlugin._split_subcommand
    assert split("/jm rand") == ("rand", [])
    assert split("/jm random week") == ("rand", ["week"])
    assert split("/jm 随机") == ("rand", [])
    assert split("/jm 推荐 巨乳") == ("rand", ["巨乳"])

    parse = plugin_module.JmComicPlugin._parse_rand_tokens
    assert parse([]) == ("day", "")
    assert parse(["week"]) == ("week", "")
    assert parse(["本月"]) == ("month", "")
    assert parse(["week", "巨乳"]) == ("week", "巨乳")
    assert parse(["巨乳", "人妻"]) == ("day", "巨乳 人妻")
    try:
        parse(["x" * 41])
    except ValueError:
        pass
    else:
        raise AssertionError("超长关键词应报错")


def test_sent_albums_bookkeeping(tmp_path: Path):
    plugin = build_plugin(tmp_path)
    plugin._mark_album_sent("123")
    plugin._mark_album_sent("not-a-number")
    assert "123" in plugin._sent_albums
    assert "not-a-number" not in plugin._sent_albums

    # 记录应当落盘，重建插件后仍能读到
    reloaded = build_plugin(tmp_path)
    assert "123" in reloaded._sent_albums

    # 超过 1000 条时淘汰最旧的记录
    plugin._sent_albums["123"] = 0.0  # 造一个最旧的记录
    for index in range(1005):
        plugin._sent_albums[str(10000 + index)] = float(index + 1)
    plugin._mark_album_sent("999999")
    assert len(plugin._sent_albums) == 1000
    assert "123" not in plugin._sent_albums


def test_do_rand_skips_sent(tmp_path: Path):
    import asyncio as _asyncio
    import types as _types

    plugin = build_plugin(tmp_path)
    plugin._mark_album_sent("111")

    class _Client:
        @staticmethod
        def day_ranking(page=1):
            return _types.SimpleNamespace(
                content=[("111", "已发过的"), ("222", "新的")], total=2, page_count=1
            )

    async def _get_option(user_id=None):
        client = _Client()
        return _types.SimpleNamespace(build_jm_client=lambda: client)

    sent_texts = []
    details = []

    async def _safe_send(event, text):
        sent_texts.append(text)

    async def _do_detail(event, album_id):
        details.append(album_id)

    plugin._get_option = _get_option
    plugin._safe_send = _safe_send
    plugin._do_detail = _do_detail

    _asyncio.run(plugin._do_rand(_FakeEvent(), "day", ""))

    assert details == ["222"], details
    assert "222" in plugin._sent_albums
    assert "111" not in sent_texts


def test_split_subcommand(_tmp_path: Path):
    split = plugin_module.JmComicPlugin._split_subcommand
    assert split("/jm 123") == ("download", ["123"])
    assert split("/jm download 123 1-5") == ("download", ["123", "1-5"])
    assert split("/jm z 123") == ("zip", ["123"])
    assert split("/jm zip 123") == ("zip", ["123"])
    assert split("/jm stop") == ("stop", [])
    assert split("/jm clean") == ("clean", [])
    assert split("/jm d 123") == ("detail", ["123"])
    assert split("/jm s 巨乳 人妻 2") == ("search", ["巨乳", "人妻", "2"])
    assert split("/jm r week 2") == ("rank", ["week", "2"])
    assert split("/jm") == ("help", [])
    # 不是子命令也不是纯数字 ID，就当成搜索关键词
    assert split("/jm blah") == ("search", ["blah"])
    # 某些平台会把命令前缀剥掉再交给 handler
    assert split("123") == ("download", ["123"])
    assert split("stop") == ("stop", [])


def test_cleanup_expired(tmp_path: Path):
    import os as _os
    import time as _time

    plugin = build_plugin(tmp_path)
    plugin.cover_keep_days = 0
    user_dir = plugin._user_base_dir("u1", create=True)
    old_album = user_dir / "123"
    old_album.mkdir()
    (old_album / "1.jpg").write_bytes(b"x")
    old_zip = user_dir / "123.zip"
    old_zip.write_bytes(b"x")
    pdf_dir = user_dir / "pdfs"
    pdf_dir.mkdir()
    old_pdf = pdf_dir / "123.pdf"
    old_pdf.write_bytes(b"x")
    fresh = user_dir / "456"
    fresh.mkdir()
    (fresh / "1.jpg").write_bytes(b"x")
    cache_dir = user_dir / "cache"
    cache_dir.mkdir()
    keep = cache_dir / "keep.bin"
    keep.write_bytes(b"x")
    cover_dir = plugin.cover_dir
    cover = cover_dir / "cover_123.jpg"
    cover.write_bytes(b"x")

    old_time = _time.time() - 10 * 86400
    for path in (old_album / "1.jpg", old_zip, old_pdf, keep, cover):
        _os.utime(path, (old_time, old_time))
        _os.utime(path.parent, (old_time, old_time))

    removed = plugin._cleanup_expired(7)
    assert removed >= 3, removed
    assert not old_album.exists()
    assert not old_zip.exists()
    assert not old_pdf.exists()
    assert fresh.exists()
    assert keep.exists()
    assert cover.exists(), "auto cleanup must leave cover retention to cover_keep_days"
    assert plugin._cleanup_expired(0) == 0


class _FakeEvent:
    def __init__(self, user="u1", message="", group_id=None, admin=False):
        self.user = user
        self.message_str = message
        self.group_id = group_id
        self._admin = admin
        self.sent = []
        self.stopped = False

    def get_sender_id(self):
        return self.user

    def get_group_id(self):
        return self.group_id

    def is_admin(self):
        return self._admin

    def stop_event(self):
        self.stopped = True

    def plain_result(self, text):
        self.sent.append(text)
        return _Plain(text)

    def chain_result(self, chain):
        self.sent.append(chain)
        return chain

    async def send(self, result):
        self.sent.append(getattr(result, "text", result))


def test_progress_reporter_start(tmp_path: Path):
    import asyncio

    plugin = build_plugin(tmp_path)
    event = _FakeEvent()

    class _Photo:
        def __init__(self):
            self.count = 2

        def __len__(self):
            return self.count

    class _Album:
        title = "测试本子"

        def __init__(self):
            self.photos = [_Photo(), _Photo()]

        def __len__(self):
            return len(self.photos)

        def __getitem__(self, index):
            return self.photos[index]

    async def scenario():
        reporter = plugin_module._ProgressReporter(plugin, event, "123", None, 1)
        reporter.start_album(_Album())
        await asyncio.sleep(0.05)
        return reporter

    reporter = asyncio.run(scenario())
    assert reporter.total_photos == 2
    assert reporter.total_images == 4
    assert event.sent and "测试本子" in event.sent[0]
    assert "2 章 / 4 页" in event.sent[0]


def test_stop_without_job(tmp_path: Path):
    import asyncio

    plugin = build_plugin(tmp_path)
    event = _FakeEvent(user="u1")

    results = asyncio.run(plugin._accept_stop(event, []))
    assert results and "当前没有进行中的下载任务" in results[0].text

    plugin._user_jobs["u1"] = 1
    results = asyncio.run(plugin._accept_stop(event, []))
    assert "已取消排队中的下载任务" in results[0].text
    assert "u1" in plugin._cancel_requests

    plugin._user_jobs.clear()
    plugin._cancel_requests.clear()
    job = {"album_id": "123", "cancel": __import__("threading").Event(), "control": None}
    plugin._active_jobs["u1"] = job
    results = asyncio.run(plugin._accept_stop(event, []))
    assert "已请求停止" in results[0].text
    assert job["cancel"].is_set()


def test_pica_signature_and_headers(tmp_path: Path):
    from pica.client import PicaClient, _sign

    signature = _sign("comics/abc/eps?page=1", "1700000000", "get")
    assert len(signature) == 64
    assert signature == signature.lower()
    assert _sign("comics/abc/eps?page=1", "1700000000", "get") == signature
    assert _sign("comics/abc/eps?page=2", "1700000000", "get") != signature

    client = PicaClient(token="tok")
    headers = client._headers("comics/abc", "GET")
    assert headers["authorization"] == "tok"
    assert headers["api-key"].startswith("C69")
    assert headers["app-version"]


def test_pica_image_url(tmp_path: Path):
    from pica.client import PicaClient

    assert (
        PicaClient.image_url(
            {"media": {"fileServer": "https://s3.picacomic.com", "path": "abc.jpg"}}
        )
        == "https://s3.picacomic.com/static/abc.jpg"
    )
    assert PicaClient.image_url({}) == ""


def test_parse_chapter_spec(tmp_path: Path):
    parse = plugin_module.JmComicPlugin._parse_chapter_spec
    assert parse("all") is None
    assert parse("") is None
    assert parse("3") == [(3, 3)]
    assert parse("1-5,8") == [(1, 5), (8, 8)]
    for bad in ("0", "5-1", "x", "-2"):
        try:
            parse(bad)
        except ValueError:
            continue
        raise AssertionError(f"应当拒绝 {bad}")


def test_select_pica_episodes(tmp_path: Path):
    episodes = [
        {"_id": "a", "title": "第二话", "order": "2"},
        {"_id": "b", "title": "第一话", "order": "1"},
    ]
    selected = plugin_module.JmComicPlugin._select_pica_episodes(episodes, [(1, 1)])
    assert [index for index, _ in selected] == [1]
    assert selected[0][1]["_id"] == "b"
    everything = plugin_module.JmComicPlugin._select_pica_episodes(episodes, None)
    assert [index for index, _ in everything] == [1, 2]


def test_parse_pica_tokens(tmp_path: Path):
    parse = plugin_module.JmComicPlugin._parse_pica_tokens
    assert parse(["abc123", "1-3", "--quality=60"]) == (
        "abc123",
        "1-3",
        {"quality": "60"},
    )
    assert parse(["abc123"]) == ("abc123", "all", {})
    for bad in ([], ["!!"], ["abc123", "1", "2"], ["abc123", "--foo=1"]):
        try:
            parse(bad)
        except ValueError:
            continue
        raise AssertionError(f"应当拒绝 {bad}")


def test_split_pica_subcommand(tmp_path: Path):
    split = plugin_module.JmComicPlugin._split_pica_subcommand
    assert split("/pica s 关键词") == ("search", ["关键词"])
    assert split("/pica 1234567890abcdef12345678") == (
        "download",
        ["1234567890abcdef12345678"],
    )
    assert split("/pica z abc123") == ("zip", ["abc123"])
    assert split("/pica") == ("help", [])
    assert split("/bika stop") == ("stop", [])


def test_pica_download_writes_zip(tmp_path: Path):
    import asyncio
    import threading

    plugin = build_plugin(tmp_path)
    plugin.config["pica_concurrency"] = 2

    class _FakeClient:
        async def comic(self, comic_id):
            return {"title": "测试本子", "epsCount": 1}

        async def episodes(self, comic_id):
            return [{"_id": "ep1", "title": "第一话", "order": "1"}]

        async def pages(self, comic_id, ep_id):
            return [
                {"media": {"fileServer": "https://x", "path": f"{i}.jpg"}}
                for i in (1, 2)
            ]

        def image_url(self, page):
            return "https://x/static/" + page["media"]["path"]

        async def download_image(self, url, dest):
            dest.write_bytes(b"fake-jpeg-data")

    async def _fake_send_file(event, path, caption):
        return True

    plugin._get_pica_client = lambda: _FakeClient()
    plugin._send_file = _fake_send_file
    job = {"cancel": threading.Event(), "stage": ""}
    event = _FakeEvent()
    targets = asyncio.run(
        plugin._pica_download_and_send(
            event, "abc123", "all", None, True, 85, 0, job
        )
    )
    zips = [path for path in targets if str(path).endswith(".zip")]
    assert zips and zips[0].exists(), targets
    with zipfile.ZipFile(zips[0]) as archive:
        assert len(archive.namelist()) == 2
    assert any("测试本子" in text for text in event.sent)


def test_cleanup_expired_pica_per_album(tmp_path: Path):
    import os
    import time

    plugin = build_plugin(tmp_path)
    user_dir = plugin._user_base_dir("u1", create=True)
    old_album = user_dir / "pica" / "old_1"
    old_album.mkdir(parents=True)
    (old_album / "001.jpg").write_bytes(b"x")
    new_album = user_dir / "pica" / "new_2"
    new_album.mkdir()
    (new_album / "001.jpg").write_bytes(b"x")
    old = time.time() - 10 * 86400
    os.utime(old_album, (old, old))

    removed = plugin._cleanup_expired(3)

    assert removed == 1
    assert not old_album.exists()
    assert new_album.exists()
    assert (user_dir / "pica").is_dir()


def test_cleanup_counts_pica_albums_not_container(tmp_path: Path):
    import asyncio
    import os
    import time

    plugin = build_plugin(tmp_path)
    plugin.cleanup_mode = "count"
    plugin.max_albums = 1
    user_dir = plugin._user_base_dir("u1", create=True)

    jm_album = user_dir / "111"
    jm_album.mkdir()
    (jm_album / "001.jpg").write_bytes(b"x")
    old = time.time() - 3 * 86400
    os.utime(jm_album, (old, old))

    pica_album = user_dir / "pica" / "abc123_漫画"
    pica_album.mkdir(parents=True)
    (pica_album / "001.jpg").write_bytes(b"x")

    asyncio.run(plugin._cleanup_old_albums("u1"))

    assert (user_dir / "pica").is_dir()
    assert pica_album.is_dir()
    assert not jm_album.exists()


def test_alias_and_keyword_fallback(tmp_path: Path):
    from pica.plugin import PicaMixin

    split = plugin_module.JmComicPlugin._split_subcommand
    assert split("/jm 下载 123") == ("download", ["123"])
    assert split("/jm 打包 123") == ("zip", ["123"])
    assert split("/jm 帮助") == ("help", [])
    assert split("/jm 全彩") == ("search", ["全彩"])
    assert split("/jm 123")[0] == "download"

    pica_split = PicaMixin._split_pica_subcommand
    assert pica_split("/pica 搜索 测试") == ("search", ["测试"])
    assert pica_split("/pica 随便看看") == ("search", ["随便看看"])
    assert pica_split("/pica 停止") == ("stop", [])
    assert pica_split("/pica 6837ffb2a5420e3b6c80dc1c")[0] == "download"


def test_pdf_cache_keys_are_platform_scoped(tmp_path: Path):
    plugin = build_plugin(tmp_path)
    jm_key = plugin._pdf_key("123456", (1, 2), 85, 0)
    pica_key = plugin._pdf_key("pica_abc123", (1, 2), 85, 0)
    assert jm_key != pica_key
    assert "pica_" in pica_key
    plugin.sent_albums_path.parent.mkdir(parents=True, exist_ok=True)
    plugin._mark_album_sent("pica_abc123")
    assert "pica_abc123" in plugin._sent_albums
    assert "123456" not in plugin._sent_albums


def test_pica_token_reauth(tmp_path: Path):
    import asyncio
    import json

    from pica.client import PicaClient

    class _FakeResponse:
        def __init__(self, status, text):
            self.status = status
            self._text = text

        async def __aenter__(self):
            return self

        async def __aexit__(self, *exc):
            return False

        async def text(self):
            return self._text

    class _FakeSession:
        closed = False

        def __init__(self, responses):
            self.responses = list(responses)
            self.calls = []

        def request(self, method, url, **kwargs):
            self.calls.append((method, url))
            return _FakeResponse(*self.responses.pop(0))

    client = PicaClient(account="u", password="p", token_file=tmp_path / "token.json")
    client.token = "expired"
    client._session = _FakeSession(
        [
            (401, json.dumps({"code": 401, "error": "1005", "message": "unauthorized"})),
            (200, json.dumps({"code": 200, "data": {"token": "fresh-token"}})),
            (200, json.dumps({"code": 200, "data": {"comics": {"docs": []}}})),
        ]
    )
    data = asyncio.run(client.search("x"))
    assert data == {"comics": {"docs": []}}
    assert client.token == "fresh-token"
    assert len(client._session.calls) == 3
    assert client._session.calls[1][1].endswith("auth/sign-in")


def test_pica_docs_shapes(tmp_path: Path):
    plugin = build_plugin(tmp_path)
    docs = [{"_id": "a"}, {"_id": "b"}]
    assert plugin._pica_docs({"comics": {"docs": docs}}) == docs
    assert plugin._pica_docs({"comics": docs}) == docs  # 排行榜真实形状
    assert plugin._pica_docs(docs) == docs
    assert plugin._pica_docs({"docs": docs}) == docs
    assert plugin._pica_docs(None) == []
    assert plugin._pica_docs({"comics": {"docs": [1, "x"]}}) == []


def test_pica_categories_and_lines(tmp_path: Path):
    plugin = build_plugin(tmp_path)
    assert plugin._pica_categories({"categories": ["全彩", "長篇"]}) == "全彩/長篇"
    assert plugin._pica_categories({"categories": [{"name": "短篇"}]}) == "短篇"
    assert plugin._pica_categories({}) == ""
    line = plugin._pica_comic_line(1, {"title": "标题", "_id": "abc", "author": "作者", "likesCount": 3})
    assert line.startswith("1. 标题  [abc]")
    assert "作者" in line and "3赞" in line


def test_pica_ranking_accepts_list_payload(tmp_path: Path):
    import asyncio

    plugin = build_plugin(tmp_path)

    class _FakeClient:
        async def leaderboard(self, tt, ct):
            # 真实接口：comics 是数组而不是 {docs: []}
            return {"comics": [{"_id": "aaa111", "title": "榜单本子", "likesCount": 9}]}

        def thumb_url(self, comic):
            return ""

    plugin._get_pica_client = lambda: _FakeClient()
    event = _FakeEvent()
    asyncio.run(plugin._do_pica_ranking(event, "week"))
    text = "\n".join(str(item) for item in event.sent)
    assert "榜单本子" in text and "aaa111" in text


def test_pica_login_reports_token(tmp_path: Path):
    import asyncio

    plugin = build_plugin(tmp_path)
    plugin.config["pica_account"] = "user1"
    plugin.config["pica_password"] = "pass1"

    class _FakeClient:
        async def ensure_token(self):
            return "t" * 348

    plugin._get_pica_client = lambda: _FakeClient()
    event = _FakeEvent()
    asyncio.run(plugin._do_pica_login(event))
    text = "\n".join(str(item) for item in event.sent)
    assert "登录正常" in text and "348" in text


def test_pica_rand_with_keyword(tmp_path: Path):
    import asyncio

    plugin = build_plugin(tmp_path)

    class _FakeClient:
        async def search(self, keyword, page, sort="dd"):
            return {"comics": {"docs": [{"_id": "abcdef0123456789abcdef01", "title": "随机的本子"}]}}

        async def comic(self, comic_id):
            return {"title": "随机的本子", "epsCount": 1, "pagesCount": 2}

        async def leaderboard(self, tt, ct):
            return {"comics": []}

        def thumb_url(self, comic):
            return ""

    plugin._get_pica_client = lambda: _FakeClient()
    event = _FakeEvent()
    asyncio.run(plugin._do_pica_rand(event, "关键词", "day"))
    text = "\n".join(str(item) for item in event.sent)
    assert "随机推荐" in text and "abcdef0123456789abcdef01" in text
    assert "pica_abcdef0123456789abcdef01" in plugin._sent_albums


def test_alias_roundtrip(tmp_path: Path):
    import time

    plugin = build_plugin(tmp_path)
    key = plugin._safe_user_dir("u1")
    plugin._remember_ids(key, "jm", ["111", "222", "333"])
    assert plugin._resolve_alias(key, "jm", "2") == "222"
    assert plugin._resolve_alias(key, "jm", "4") is None
    assert plugin._resolve_alias(key, "pica", "1") is None
    assert plugin._resolve_alias(key, "jm", "abc") is None
    plugin._recent_ids[key]["at"] = time.time() - plugin._alias_ttl - 5
    assert plugin._resolve_alias(key, "jm", "1") is None
    assert key not in plugin._recent_ids


def test_pica_pages_use_episode_order(tmp_path: Path):
    import asyncio
    import threading

    plugin = build_plugin(tmp_path)
    seen = {}

    class _FakeClient:
        async def comic(self, comic_id):
            return {"title": "测试本子", "epsCount": 1}

        async def episodes(self, comic_id):
            return [{"_id": "deadbeefdeadbeefdeadbeef", "title": "第一话", "order": 7}]

        async def pages(self, comic_id, episode_ref):
            seen["ref"] = episode_ref
            return [{"media": {"fileServer": "https://x", "path": "1.jpg"}}]

        def image_url(self, page):
            return "https://x/static/1.jpg"

        async def download_image(self, url, dest):
            dest.write_bytes(b"fake")

    async def _fake_send_file(event, path, caption):
        return True

    plugin._get_pica_client = lambda: _FakeClient()
    plugin._send_file = _fake_send_file
    job = {"cancel": threading.Event(), "stage": ""}
    asyncio.run(
        plugin._pica_download_and_send(_FakeEvent(), "abc123", "all", None, True, 85, 0, job)
    )
    assert seen["ref"] == "7"


def test_private_only_and_allowed_users(tmp_path: Path):
    plugin = build_plugin(tmp_path)
    # 默认 private_only=True：私聊允许、群聊拒绝
    assert plugin._check_access(_FakeEvent(user="u1", group_id=None)) is None
    assert "私聊" in (plugin._check_access(_FakeEvent(user="u1", group_id="g1")) or "")

    # 用户白名单对私聊和群聊均生效
    plugin.allowed_users = {"owner"}
    assert plugin._check_access(_FakeEvent(user="owner", group_id=None)) is None
    assert "权限" in (plugin._check_access(_FakeEvent(user="other", group_id=None)) or "")

    # 关闭 private_only 后按 allowed_groups 校验
    plugin.private_only = False
    plugin.allowed_users = set()
    plugin.allowed_groups = {"g1"}
    assert plugin._check_access(_FakeEvent(user="u1", group_id="g1")) is None
    assert "未授权" in (plugin._check_access(_FakeEvent(user="u1", group_id="g2")) or "")


def test_commands_call_stop_event(tmp_path: Path):
    import asyncio

    plugin = build_plugin(tmp_path)
    plugin._start_task = lambda fn, *a: None  # 不真正发网络请求

    async def run():
        for cmd in ("/jm rand", "/jm s 关键词", "/jm r week", "/jm d 123", "/jm status", "/pica help"):
            ev = _FakeEvent(user="u1", message=cmd)
            gen = plugin.command_pica(ev) if cmd.startswith("/pica") else plugin.command_jm(ev)
            out = [item async for item in gen]
            assert ev.stopped, f"{cmd} 必须调用 stop_event()"
            assert out, f"{cmd} 应返回反馈消息"

    asyncio.run(run())


def test_sent_albums_persists_pica_keys(tmp_path: Path):
    plugin = build_plugin(tmp_path)
    plugin._mark_album_sent("123456")
    plugin._mark_album_sent("pica_abcdef0123456789abcdef01")
    reloaded = build_plugin(tmp_path)
    assert "123456" in reloaded._sent_albums
    assert "pica_abcdef0123456789abcdef01" in reloaded._sent_albums


def test_jm_option_dict_and_client_failover(tmp_path: Path):
    import asyncio
    import types as _types

    plugin = plugin_module.JmComicPlugin(
        context=None,
        config={
            "download_dir": str(tmp_path / "downloads"),
            "jm_client_impl": "api",
            "jm_fallback_client": True,
            "jm_proxy": "http://192.168.1.2:7890",
            "jm_timeout": 35,
            "jm_retry_times": 6,
            "jm_cookies": "AVS=abc123456; foo=bar",
            "jm_domains": "a.example.com, b.example.com",
        },
    )
    opt_dict = plugin._build_jm_option_dict()
    client_cfg = opt_dict["client"]
    assert client_cfg["impl"] == "api"
    assert client_cfg["retry_times"] == 6
    assert client_cfg["postman"]["meta_data"]["timeout"] == 35
    assert client_cfg["postman"]["meta_data"]["proxies"] == {
        "http": "http://192.168.1.2:7890",
        "https": "http://192.168.1.2:7890",
    }
    assert client_cfg["postman"]["meta_data"]["cookies"] == {"AVS": "abc123456", "foo": "bar"}
    assert client_cfg["domain"] == {"api": ["a.example.com", "b.example.com"]}

    # 验证 api 失败时自动回退 html
    tried = []

    async def _fake_get_option(user_id=None, impl_override=None):
        tried.append(impl_override)

        class _Client:
            def probe(self):
                if impl_override == "api":
                    raise plugin_module.RequestRetryAllFailException("api down")
                return "ok-from-html"

        return _types.SimpleNamespace(build_jm_client=lambda: _Client())

    plugin._get_option = _fake_get_option
    val, _opt, _cli, used_impl = asyncio.run(
        plugin._call_jm_with_fallback("u1", "测试", lambda c, _o: c.probe(), timeout=10)
    )
    assert val == "ok-from-html"
    assert used_impl == "html"
    assert tried == ["api", "html"]


def test_jm_rand_skips_broken_detail_and_does_not_mark_failed(tmp_path: Path):
    import asyncio
    import types as _types

    plugin = build_plugin(tmp_path)
    plugin.jm_fallback_client = False

    class _FakeAlbum:
        title = "正常本子"
        author = "作者A"
        likes = 100
        tags = ["全彩"]

        def __len__(self):
            return 0

        def __iter__(self):
            return iter([])

    class _Client:
        @staticmethod
        def day_ranking(page=1):
            return _types.SimpleNamespace(content=[("1001", "坏本子"), ("1002", "好本子")])

        @staticmethod
        def get_album_detail(aid):
            if aid == "1001":
                raise plugin_module.MissingAlbumPhotoException("login required")
            return _FakeAlbum()

    async def _fake_get_option(user_id=None, impl_override=None):
        return _types.SimpleNamespace(build_jm_client=lambda: _Client())

    plugin._get_option = _fake_get_option
    ev = _FakeEvent()
    asyncio.run(plugin._do_rand(ev, "day", ""))
    assert "1002" in plugin._sent_albums
    assert "1001" not in plugin._sent_albums


def test_render_pdf_skips_corrupted_images(tmp_path: Path):
    plugin = build_plugin(tmp_path)
    src = tmp_path / "imgs"
    src.mkdir()
    good = src / "1.jpg"
    bad = src / "2.jpg"
    Image.new("RGB", (30, 30), (10, 20, 30)).save(good)
    bad.write_bytes(b"not-a-valid-image-html-error")
    out = tmp_path / "out.pdf"
    ok, err, skipped = plugin._render_pdf_detailed([good, bad], out, quality=80, max_size=0)
    assert ok, err
    assert skipped == 1
    assert out.exists() and out.stat().st_size > 200


def test_pica_spec_cache_keys_no_collision(tmp_path: Path):
    plugin = build_plugin(tmp_path)
    r_disjoint = plugin._parse_chapter_spec("1,5")
    r_range = plugin._parse_chapter_spec("1-5")
    t1 = plugin._pica_spec_token("1,5", r_disjoint)
    t2 = plugin._pica_spec_token("1-5", r_range)
    assert t1 != t2
    p1, _ = plugin._pdf_output_path("u1", "pica_abc", plugin._full_range(r_disjoint), 85, 0, spec_override=t1)
    p2, _ = plugin._pdf_output_path("u1", "pica_abc", plugin._full_range(r_range), 85, 0, spec_override=t2)
    assert p1.name != p2.name


def test_pica_search_keeps_trailing_digits_in_keyword(tmp_path: Path):
    import asyncio

    plugin = build_plugin(tmp_path)
    plugin.config["pica_token"] = "tok"
    captured = []
    plugin._start_task = lambda fn, *a: captured.append(a)

    ev1 = _FakeEvent(user="u1", message="/pica s 崩坏3")
    asyncio.run(plugin._accept_pica_entry(ev1))
    assert captured[-1][1:] == ("崩坏3", 1), captured[-1]

    ev2 = _FakeEvent(user="u1", message="/pica s 崩坏3 2")
    asyncio.run(plugin._accept_pica_entry(ev2))
    assert captured[-1][1:] == ("崩坏3", 2), captured[-1]


def test_pica_and_jm_alias_on_detail_zip_eps(tmp_path: Path):
    import asyncio

    plugin = build_plugin(tmp_path)
    plugin.config["pica_token"] = "tok"
    captured = []
    plugin._start_task = lambda fn, *a: captured.append((fn.__name__, a))

    user_key = plugin._safe_user_dir("u1")
    plugin._remember_ids(user_key, "pica", ["abcdef0123456789abcdef01"])
    asyncio.run(plugin._accept_pica_entry(_FakeEvent(user="u1", message="/pica d 1")))
    assert captured[-1][0] == "_do_pica_detail" and captured[-1][1][1] == "abcdef0123456789abcdef01"
    asyncio.run(plugin._accept_pica_entry(_FakeEvent(user="u1", message="/pica eps 1")))
    assert captured[-1][0] == "_do_pica_episodes" and captured[-1][1][1] == "abcdef0123456789abcdef01"
    asyncio.run(plugin._accept_pica_entry(_FakeEvent(user="u1", message="/pica z 1")))
    assert captured[-1][0] == "_pica_download_task" and captured[-1][1][1] == "abcdef0123456789abcdef01"

    plugin._remember_ids(user_key, "jm", ["422866"])
    asyncio.run(plugin._accept_detail(_FakeEvent(user="u1", message="/jm d 1"), ["1"]))
    assert captured[-1][0] == "_do_detail" and captured[-1][1][1] == "422866"


def test_pica_channel_failover_and_image_retry(tmp_path: Path):
    import asyncio
    import json

    from pica.client import PicaClient

    class _FakeResp:
        def __init__(self, status, body, headers=None):
            self.status = status
            self._body = body
            self.headers = headers or {}

        async def __aenter__(self):
            return self

        async def __aexit__(self, *exc):
            return False

        async def text(self):
            return self._body if isinstance(self._body, str) else self._body.decode()

        async def read(self):
            return self._body if isinstance(self._body, bytes) else self._body.encode()

    class _FakeSess:
        closed = False

        def __init__(self, responses):
            self.responses = list(responses)
            self.channels = []

        def request(self, method, url, **kwargs):
            self.channels.append(kwargs["headers"]["app-channel"])
            return self.responses.pop(0)

        def get(self, url, **kwargs):
            return self.responses.pop(0)

    client = PicaClient(token="tok", channel="2")
    client._session = _FakeSess(
        [
            _FakeResp(502, "<html>Bad Gateway</html>"),
            _FakeResp(200, json.dumps({"code": 200, "data": {"comics": []}})),
        ]
    )
    data = asyncio.run(client.leaderboard())
    assert data == {"comics": []}
    assert client._session.channels == ["2", "3"]
    assert client._active_channel == "3"

    # 测试图片下载遇到 503 与 HTML 假 200 会重试，最终成功
    client._session = _FakeSess(
        [
            _FakeResp(503, b"Service Unavailable"),
            _FakeResp(200, b"<html>cloudflare error</html>", {"Content-Type": "text/html"}),
            _FakeResp(200, b"\xff\xd8\xffreal-jpeg", {"Content-Type": "image/jpeg"}),
        ]
    )
    img_dest = tmp_path / "img.jpg"
    asyncio.run(client.download_image("https://s3.picacomic.com/static/1.jpg", img_dest))
    assert img_dest.read_bytes() == b"\xff\xd8\xffreal-jpeg"


def test_pica_single_image_failure_does_not_abort_comic(tmp_path: Path):
    import asyncio
    import threading

    plugin = build_plugin(tmp_path)

    class _FakeClient:
        async def comic(self, comic_id):
            return {"title": "容错本子", "epsCount": 1}

        async def episodes(self, comic_id):
            return [{"_id": "ep1", "title": "第一话", "order": 1}]

        async def pages(self, comic_id, ep_id):
            return [
                {"media": {"fileServer": "https://x", "path": "1.jpg"}},
                {"media": {"fileServer": "https://x", "path": "broken.jpg"}},
            ]

        def image_url(self, page):
            return "https://x/static/" + page["media"]["path"]

        async def download_image(self, url, dest):
            if "broken" in url:
                raise RuntimeError("404 broken image")
            dest.write_bytes(b"ok-img")

    async def _fake_send_file(event, path, caption):
        return True

    plugin._get_pica_client = lambda: _FakeClient()
    plugin._send_file = _fake_send_file
    ev = _FakeEvent()
    job = {"cancel": threading.Event(), "stage": ""}
    targets = asyncio.run(
        plugin._pica_download_and_send(ev, "abc123", "all", None, True, 85, 0, job)
    )
    zips = [p for p in targets if str(p).endswith(".zip")]
    assert zips and zips[0].exists()
    assert any("1 张图片" in str(t) for t in ev.sent)


def test_pica_send_failure_does_not_falsely_downgrade(tmp_path: Path):
    import asyncio
    import threading

    plugin = build_plugin(tmp_path)
    build_calls = []

    class _FakeClient:
        async def comic(self, comic_id):
            return {"title": "小本子", "epsCount": 1}

        async def episodes(self, comic_id):
            return [{"_id": "ep1", "title": "第一话", "order": 1}]

        async def pages(self, comic_id, ep_id):
            return [{"media": {"fileServer": "https://x", "path": "1.jpg"}}]

        def image_url(self, page):
            return "https://x/static/" + page["media"]["path"]

        async def download_image(self, url, dest):
            Image.new("RGB", (20, 20), (1, 2, 3)).save(dest)

    orig_build = plugin._build_pdf

    async def _tracked_build(*a, **k):
        build_calls.append(a)
        return await orig_build(*a, **k)

    async def _failing_send(event, path, caption):
        return False  # 模拟 NapCat 路径错误而非文件超限

    plugin._get_pica_client = lambda: _FakeClient()
    plugin._build_pdf = _tracked_build
    plugin._send_file = _failing_send
    ev = _FakeEvent()
    job = {"cancel": threading.Event(), "stage": ""}
    asyncio.run(plugin._pica_download_and_send(ev, "abc123", "all", None, False, 85, 0, job))
    assert len(build_calls) == 1, "未超限时发送失败不应误触发降清重压"


def test_clean_non_admin_only_cleans_own_dir(tmp_path: Path):
    import asyncio
    import os
    import time

    plugin = build_plugin(tmp_path)
    u1_old = plugin._user_base_dir("u1", create=True) / "111"
    u2_old = plugin._user_base_dir("u2", create=True) / "222"
    u1_old.mkdir()
    u2_old.mkdir()
    old = time.time() - 10 * 86400
    os.utime(u1_old, (old, old))
    os.utime(u2_old, (old, old))

    asyncio.run(plugin._accept_clean(_FakeEvent(user="u1", admin=False), []))
    assert not u1_old.exists()
    assert u2_old.exists(), "非管理员不能清理其他用户的目录"

    asyncio.run(plugin._accept_clean(_FakeEvent(user="u1", admin=True), []))
    assert not u2_old.exists()


def test_status_command(tmp_path: Path):
    import asyncio

    plugin = build_plugin(tmp_path)
    res = asyncio.run(plugin._accept_status(_FakeEvent(user="u1"), []))
    assert res and "v3.6.4" in res[0].text and "主=api" in res[0].text and "jmcomic=" in res[0].text


def test_call_jm_fallback_when_build_client_fails(tmp_path: Path):
    import asyncio
    import types as _types

    plugin = build_plugin(tmp_path)
    plugin.jm_client_impl = "api"
    plugin.jm_fallback_client = True

    async def _fake_get_option(user_id=None, impl_override=None):
        if impl_override == "api":
            def _boom():
                raise RuntimeError("api domain init network failure")
            return _types.SimpleNamespace(build_jm_client=_boom)
        return _types.SimpleNamespace(
            build_jm_client=lambda: _types.SimpleNamespace(ping=lambda: "html-ok")
        )

    plugin._get_option = _fake_get_option
    val, _opt, _cli, used = asyncio.run(
        plugin._call_jm_with_fallback("u1", "初始化回退", lambda c, _o: c.ping(), timeout=10)
    )
    assert val == "html-ok" and used == "html"


def test_pica_proxy_normalization_and_token_only_expiry(tmp_path: Path):
    import asyncio

    from pica.client import PicaAuthError, PicaClient

    client = PicaClient(token="manual-expired-tok", proxy="127.0.0.1:7890")
    assert client.proxy == "http://127.0.0.1:7890"
    try:
        asyncio.run(client.ensure_token(force=True))
    except PicaAuthError as exc:
        assert "pica_token" in str(exc)
    else:
        raise AssertionError("纯 token 模式 force=True 应抛出 PicaAuthError")


def test_jm_rand_uses_collected_candidates_if_later_page_fails(tmp_path: Path):
    import asyncio
    import types as _types

    plugin = build_plugin(tmp_path)
    plugin.jm_fallback_client = False
    calls = {"rank": 0}

    class _Client:
        @staticmethod
        def day_ranking(page=1):
            calls["rank"] += 1
            if calls["rank"] == 1:
                return _types.SimpleNamespace(content=[("9001", "第一页好本子")])
            raise RuntimeError("second page timeout")

    async def _fake_get_option(user_id=None, impl_override=None):
        return _types.SimpleNamespace(build_jm_client=lambda: _Client())

    details = []

    async def _fake_detail(event, aid):
        details.append(aid)
        return True

    plugin._get_option = _fake_get_option
    plugin._do_detail = _fake_detail
    asyncio.run(plugin._do_rand(_FakeEvent(), "day", ""))
    assert details == ["9001"] and "9001" in plugin._sent_albums


def test_help_and_stop_enforce_access_control(tmp_path: Path):
    import asyncio

    plugin = build_plugin(tmp_path)
    plugin.private_only = True

    async def run():
        ev_jm_help = _FakeEvent(user="u1", message="/jm help", group_id="g1")
        out1 = [item async for item in plugin.command_jm(ev_jm_help)]
        assert out1 and "私聊" in out1[0].text

        ev_jm_stop = _FakeEvent(user="u1", message="/jm stop", group_id="g1")
        out2 = [item async for item in plugin.command_jm(ev_jm_stop)]
        assert out2 and "私聊" in out2[0].text

        ev_pica_help = _FakeEvent(user="u1", message="/pica help", group_id="g1")
        out3 = [item async for item in plugin.command_pica(ev_pica_help)]
        assert out3 and "私聊" in out3[0].text

    asyncio.run(run())


def test_pdf_cache_hit_resets_render_skipped(tmp_path: Path):
    import asyncio

    plugin = build_plugin(tmp_path)
    src = tmp_path / "imgs"
    src.mkdir()
    good = src / "1.jpg"
    bad = src / "2.jpg"
    Image.new("RGB", (30, 30), (10, 20, 30)).save(good)
    bad.write_bytes(b"broken")

    job1 = {}
    pdf1 = asyncio.run(plugin._build_pdf("u1", "555", None, 80, 0, [good, bad], job=job1))
    assert pdf1 and job1["render_skipped"] == 1

    # 第二次命中缓存时不应继承旧的 skipped=1
    job2 = {}
    pdf2 = asyncio.run(plugin._build_pdf("u1", "555", None, 80, 0, [good, bad], job=job2))
    assert pdf2 == pdf1
    assert job2["render_skipped"] == 0 and plugin._last_render_skipped == 0


def test_progress_reporter_handles_unfetched_photo_none_len(tmp_path: Path):
    import asyncio

    plugin = build_plugin(tmp_path)
    ev = _FakeEvent()

    class _UnfetchedPhoto:
        page_arr = None

        def __len__(self):
            return len(self.page_arr)  # 真实 JmPhotoDetail：未拉取时抛 TypeError

    class _Album:
        title = "真实单章本子"
        page_count = 0  # 模拟章节范围或缺失 page_count 场景

        def __init__(self):
            self.photos = [_UnfetchedPhoto()]

        def __len__(self):
            return len(self.photos)

        def __getitem__(self, i):
            return self.photos[i]

    async def run():
        reporter = plugin_module._ProgressReporter(plugin, ev, "777", None, 1)
        album = _Album()
        reporter.start_album(album)
        await asyncio.sleep(0.05)
        assert ev.sent and "真实单章本子" in ev.sent[0]
        # before_photo 时 page_arr 已加载，on_photo_start 回填页数
        loaded = _UnfetchedPhoto()
        loaded.page_arr = ["001.jpg", "002.jpg"]
        reporter.on_photo_start(loaded)
        assert reporter.total_images == 2
        reporter._last_emit = 0.0
        reporter.on_image()
        await asyncio.sleep(0.05)
        assert any("1/2 页" in str(t) for t in ev.sent), ev.sent

    asyncio.run(run())


def test_jm_download_partial_failure_triggers_fallback_and_continues(tmp_path: Path):
    import asyncio
    import threading
    import types as _types

    plugin = build_plugin(tmp_path)
    plugin.jm_client_impl = "api"
    plugin.jm_fallback_client = True

    user_dir = plugin._user_base_dir("u1", create=True)
    photo_dir = user_dir / "888" / "ch1"
    photo_dir.mkdir(parents=True)
    Image.new("RGB", (20, 20), (10, 20, 30)).save(photo_dir / "001.jpg")

    class _Album:
        def __len__(self):
            return 1

        def __getitem__(self, i):
            return "p1"

    tried_impls = []
    orig_download = plugin_module.download_album

    def _fake_download_album(album_id, option, **kwargs):
        tried_impls.append(option.impl)
        # 两条线都模拟有 1 张图拉不到，但磁盘已有 001.jpg
        dler = _types.SimpleNamespace(download_failed_image=[("img2", "404")], download_failed_photo=[])
        return (_Album(), dler)

    async def _fake_get_option(user_id=None, impl_override=None):
        return _types.SimpleNamespace(
            impl=impl_override,
            decide_image_save_dir=lambda p: str(photo_dir),
        )

    sent_files = []

    async def _fake_send_file(event, path, caption):
        sent_files.append((path, caption))
        return True

    plugin_module.download_album = _fake_download_album
    try:
        plugin._get_option = _fake_get_option
        plugin._send_file = _fake_send_file
        ev = _FakeEvent()
        job = {"cancel": threading.Event()}
        asyncio.run(plugin._download_and_send(ev, "888", True, None, 85, 0, job))
    finally:
        plugin_module.download_album = orig_download

    assert tried_impls == ["api", "html"], tried_impls
    assert len(sent_files) == 1 and sent_files[0][0].suffix == ".zip"
    assert any("缺图 1" in str(t) for t in ev.sent), ev.sent


def test_jm_download_out_of_range_chapter_shows_clear_error(tmp_path: Path):
    import asyncio
    import threading
    import types as _types

    plugin = build_plugin(tmp_path)
    plugin.jm_fallback_client = False
    orig_download = plugin_module.download_album

    class _Album:
        def __len__(self):
            return 2

        def __getitem__(self, i):
            return f"p{i}"

    plugin_module.download_album = lambda aid, opt, **kw: (
        _Album(),
        _types.SimpleNamespace(download_failed_image=[], download_failed_photo=[]),
    )
    try:
        async def _fake_opt(user_id=None, impl_override=None):
            return _types.SimpleNamespace(decide_image_save_dir=lambda p: str(tmp_path))

        plugin._get_option = _fake_opt
        ev = _FakeEvent()
        res = asyncio.run(
            plugin._download_and_send(ev, "123", True, (10, 20), 85, 0, {"cancel": threading.Event()})
        )
    finally:
        plugin_module.download_album = orig_download

    assert res == []
    assert any("超出限制" in str(t) for t in ev.sent), ev.sent


def test_pica_chapter_timeout_skips_only_that_chapter(tmp_path: Path):
    import asyncio
    import threading

    plugin = build_plugin(tmp_path)

    class _FakeClient:
        async def comic(self, comic_id):
            return {"title": "多章测试", "epsCount": 2}

        async def episodes(self, comic_id):
            return [
                {"_id": "e1", "title": "超时章", "order": 1},
                {"_id": "e2", "title": "正常章", "order": 2},
            ]

        async def pages(self, comic_id, ep_ref):
            if str(ep_ref) == "1":
                raise asyncio.TimeoutError()
            return [{"media": {"fileServer": "https://x", "path": "1.jpg"}}]

        def image_url(self, page):
            return "https://x/static/1.jpg"

        async def download_image(self, url, dest):
            dest.write_bytes(b"ok")

    async def _fake_send(event, path, caption):
        return True

    plugin._get_pica_client = lambda: _FakeClient()
    plugin._send_file = _fake_send
    ev = _FakeEvent()
    targets = asyncio.run(
        plugin._pica_download_and_send(ev, "abc123", "all", None, True, 85, 0, {"cancel": threading.Event()})
    )
    assert any(str(p).endswith(".zip") for p in targets)
    assert any("超时" in str(t) for t in ev.sent), ev.sent


def test_pica_string_code_401_reauth(tmp_path: Path):
    import asyncio
    import json

    from pica.client import PicaClient

    class _Resp:
        def __init__(self, status, text):
            self.status = status
            self._text = text

        async def __aenter__(self):
            return self

        async def __aexit__(self, *exc):
            return False

        async def text(self):
            return self._text

    class _Sess:
        closed = False

        def __init__(self, resps):
            self.resps = list(resps)

        def request(self, m, u, **kw):
            return self.resps.pop(0)

    client = PicaClient(account="u", password="p", token="old", token_file=tmp_path / "tok.json")
    client._session = _Sess(
        [
            _Resp(401, json.dumps({"code": "401", "message": "unauthorized"})),
            _Resp(200, json.dumps({"code": 200, "data": {"token": "new-tok"}})),
            _Resp(200, json.dumps({"code": 200, "data": {"comics": []}})),
        ]
    )
    data = asyncio.run(client.leaderboard())
    assert data == {"comics": []} and client.token == "new-tok"


def test_jm_option_dir_rule_isolates_multi_chapter_albums(tmp_path: Path):
    plugin = build_plugin(tmp_path)
    opt_dict = plugin._build_jm_option_dict()
    assert opt_dict["dir_rule"] == {"rule": "Bd / Aid / {Pindex:03d}_{Pid}"}


def test_jm_download_partial_failure_survives_secondary_exception(tmp_path: Path):
    import asyncio
    import threading
    import types as _types

    plugin = build_plugin(tmp_path)
    plugin.jm_client_impl = "api"
    plugin.jm_fallback_client = True

    user_dir = plugin._user_base_dir("u1", create=True)
    photo_dir = user_dir / "999" / "001_999"
    photo_dir.mkdir(parents=True)
    Image.new("RGB", (20, 20), (10, 20, 30)).save(photo_dir / "001.jpg")

    class _Album:
        def __len__(self):
            return 1

        def __getitem__(self, i):
            return "p1"

    tried = []
    orig_download = plugin_module.download_album

    def _fake_download_album(album_id, option, **kwargs):
        tried.append(option.impl)
        if option.impl == "api":
            dler = _types.SimpleNamespace(
                download_failed_image=[("img2", "404")],
                download_failed_photo=[],
            )
            return (_Album(), dler)
        # 模拟备用网页线路遇到“仅登录可见”直接抛异常：不应丢弃主线路已下载的 001.jpg
        raise plugin_module.MissingAlbumPhotoException("html login required")

    async def _fake_get_option(user_id=None, impl_override=None):
        return _types.SimpleNamespace(
            impl=impl_override,
            decide_image_save_dir=lambda p: str(photo_dir),
        )

    sent_files = []

    async def _fake_send_file(event, path, caption):
        sent_files.append((path, caption))
        return True

    plugin_module.download_album = _fake_download_album
    try:
        plugin._get_option = _fake_get_option
        plugin._send_file = _fake_send_file
        ev = _FakeEvent()
        targets = asyncio.run(
            plugin._download_and_send(ev, "999", True, None, 85, 0, {"cancel": threading.Event()})
        )
    finally:
        plugin_module.download_album = orig_download

    assert tried == ["api", "html"], tried
    assert len(sent_files) == 1 and sent_files[0][0].exists()
    assert any(str(p).endswith(".zip") for p in targets)


def test_jm_chapter_range_zip_only_packs_selected_chapters(tmp_path: Path):
    import asyncio
    import threading
    import types as _types

    plugin = build_plugin(tmp_path)
    plugin.jm_fallback_client = False

    user_dir = plugin._user_base_dir("u1", create=True)
    ch1 = user_dir / "777" / "001_7771"
    ch2 = user_dir / "777" / "002_7772"
    ch1.mkdir(parents=True)
    ch2.mkdir(parents=True)
    (ch1 / "1.jpg").write_bytes(b"ch1-img")
    (ch2 / "1.jpg").write_bytes(b"ch2-img")

    class _Album:
        def __len__(self):
            return 2

        def __getitem__(self, i):
            return ["p1", "p2"][i]

    orig_download = plugin_module.download_album
    plugin_module.download_album = lambda aid, opt, **kw: (
        _Album(),
        _types.SimpleNamespace(download_failed_image=[], download_failed_photo=[]),
    )
    try:
        async def _fake_opt(user_id=None, impl_override=None):
            mapping = {"p1": ch1, "p2": ch2}
            return _types.SimpleNamespace(decide_image_save_dir=lambda p: str(mapping[p]))

        plugin._get_option = _fake_opt
        plugin._send_file = lambda ev, p, c: asyncio.sleep(0, result=True)
        ev = _FakeEvent()
        targets = asyncio.run(
            plugin._download_and_send(ev, "777", True, (2, 2), 85, 0, {"cancel": threading.Event()})
        )
    finally:
        plugin_module.download_album = orig_download

    zip_files = [p for p in targets if p.suffix == ".zip"]
    assert len(zip_files) == 1
    with zipfile.ZipFile(zip_files[0]) as zf:
        names = zf.namelist()
    assert len(names) == 1 and "002_7772/1.jpg" in names[0], names
    assert (user_dir / "777") not in targets
    assert ch2.resolve() in [p.resolve() for p in targets]


def test_jm_proxy_normalization_and_reload_restore(tmp_path: Path):
    p_with_proxy = plugin_module.JmComicPlugin(
        context=None,
        config={"download_dir": str(tmp_path / "d1"), "jm_proxy": "127.0.0.1:7890"},
    )
    assert plugin_module.JmModuleConfig.DEFAULT_PROXIES == {
        "http": "http://127.0.0.1:7890",
        "https": "http://127.0.0.1:7890",
    }
    assert p_with_proxy._normalize_jm_proxy("direct") == {}

    # 清空 jm_proxy 后重新初始化插件，全局 DEFAULT_PROXIES 必须恢复初始值而非残留旧代理
    p_cleared = plugin_module.JmComicPlugin(
        context=None,
        config={"download_dir": str(tmp_path / "d2"), "jm_proxy": ""},
    )
    assert p_cleared._normalize_jm_proxy("") is None
    assert plugin_module.JmModuleConfig.DEFAULT_PROXIES == {}


def test_pdf_cache_hit_updates_mtime_for_lru_and_send_file_missing(tmp_path: Path):
    import asyncio
    import os
    import time

    plugin = build_plugin(tmp_path)
    plugin.pdf_cache_max = 2
    img = tmp_path / "1.jpg"
    Image.new("RGB", (20, 20), (1, 2, 3)).save(img)

    p1 = asyncio.run(plugin._build_pdf("u1", "101", None, 80, 0, [img]))
    p2 = asyncio.run(plugin._build_pdf("u1", "102", None, 80, 0, [img]))
    old_ts = time.time() - 3600
    mid_ts = time.time() - 1800
    os.utime(p1, (old_ts, old_ts))
    os.utime(p2, (mid_ts, mid_ts))

    # 再次命中 101 应刷新其 mtime，使其变为最近使用；随后新增 103 时应淘汰 102 而保留 101
    asyncio.run(plugin._build_pdf("u1", "101", None, 80, 0, [img]))
    p3 = asyncio.run(plugin._build_pdf("u1", "103", None, 80, 0, [img]))
    assert p1.exists() and p3.exists()
    assert not p2.exists(), "LRU 应淘汰最久未命中的 102 而非刚被命中的 101"

    # 待发送文件意外不存在时 _send_file 应安全返回 False 而非抛 FileNotFoundError
    ev = _FakeEvent()
    ok = asyncio.run(plugin._send_file(ev, tmp_path / "missing.pdf", "测试"))
    assert ok is False


def test_pica_space_flags_explicit_search_and_expired_alias(tmp_path: Path):
    import asyncio

    from pica.client import PicaAuthError, PicaClient

    parse = plugin_module.JmComicPlugin._parse_pica_tokens
    assert parse(["abc123", "1-2", "--quality", "70", "--MAX-SIZE", "1600"]) == (
        "abc123",
        "1-2",
        {"quality": "70", "max-size": "1600"},
    )

    plugin = build_plugin(tmp_path)
    plugin.config["pica_token"] = "tok"
    captured = []
    plugin._start_task = lambda fn, *a: captured.append((fn.__name__, a))

    # /pica z 不允许传 --quality
    res_zip = asyncio.run(
        plugin._accept_pica_download(_FakeEvent(user="u1"), ["abc123", "--quality=60"], pack=True)
    )
    assert res_zip and "不支持" in res_zip[0].text

    # 即使存在序号 1 缓存，显式 /pica s 1 也必须是搜索而不是被劫持为下载
    user_key = plugin._safe_user_dir("u1")
    plugin._remember_ids(user_key, "pica", ["abcdef0123456789abcdef01"])
    asyncio.run(plugin._accept_pica_entry(_FakeEvent(user="u1", message="/pica s 1")))
    assert captured[-1][0] == "_do_pica_search" and captured[-1][1][1] == "1"

    # 序号不存在/过期时 /pica d 9 应直接拦截提示，不发无效网络请求
    before_len = len(captured)
    res_expired = asyncio.run(plugin._accept_pica_entry(_FakeEvent(user="u1", message="/pica d 9")))
    assert len(captured) == before_len
    assert res_expired and "过期" in res_expired[0].text

    # 并发 401 强制刷新只应触发一次 login，且纯 token 失败后清空失效内存 token
    login_calls = {"n": 0}
    c_reauth = PicaClient(account="u", password="p", token="stale")

    async def _fake_login():
        login_calls["n"] += 1
        await asyncio.sleep(0.02)
        c_reauth.token = "refreshed"
        return "refreshed"

    c_reauth.login = _fake_login

    async def _concurrent_refresh():
        return await asyncio.gather(
            c_reauth.ensure_token(force=True),
            c_reauth.ensure_token(force=True),
        )

    t1, t2 = asyncio.run(_concurrent_refresh())
    assert (t1, t2) == ("refreshed", "refreshed") and login_calls["n"] == 1

    c_manual = PicaClient(token="dead-manual-token")
    try:
        asyncio.run(c_manual.ensure_token(force=True))
    except PicaAuthError:
        assert c_manual.token == ""
    else:
        raise AssertionError("应当抛出 PicaAuthError")


def test_progress_downloader_rotates_domain_on_empty_photo(tmp_path: Path):
    import asyncio
    import types as _types

    plugin = build_plugin(tmp_path)

    class _FakeClient:
        def __init__(self, responses_by_domain):
            self.domain_list = ["bad.example.com", "good.example.com"]
            self.CLIENT_CACHE = {"stale": True}
            self.responses = responses_by_domain
            self.failed = []
            self.tried = []

        def _record_domain_failure(self, domain, use_image=False):
            self.failed.append(domain)

        def get_photo_detail(self, photo_id, fetch_album=False):
            cur = self.domain_list[0]
            self.tried.append(cur)
            assert self.CLIENT_CACHE is None, "重试前应临时绕过 CLIENT_CACHE"
            return _types.SimpleNamespace(
                photo_id=photo_id,
                page_arr=list(self.responses.get(cur, [])),
                data_original_domain="cdn.example.com",
                from_album=None,
                save_path="",
            )

    async def scenario():
        reporter = plugin_module._ProgressReporter(plugin, _FakeEvent(), "1448634", None, 1)
        dler_cls = plugin._create_downloader(None, reporter)
        dler = dler_cls()
        dler.client = _FakeClient({"good.example.com": ["00001.webp", "00002.webp"]})

        fake_album = object()
        photo = _types.SimpleNamespace(
            photo_id="1448634",
            page_arr=[],
            from_album=fake_album,
            save_path="/tmp/1448634/001_1448634",
        )
        dler.before_photo(photo)
        assert photo.page_arr == ["00001.webp", "00002.webp"]
        assert photo.from_album is fake_album
        assert photo.save_path == "/tmp/1448634/001_1448634"
        assert dler.client.tried == ["good.example.com"]
        assert dler.client.failed == ["bad.example.com"]
        assert dler.client.CLIENT_CACHE == {"stale": True}

        # 全部节点均返回空图片列表时，应抛异常而不是静默成功
        dler.client = _FakeClient({})
        empty_photo = _types.SimpleNamespace(photo_id="1448634", page_arr=[], from_album=fake_album, save_path="")
        try:
            dler.before_photo(empty_photo)
        except RuntimeError as exc:
            assert "空图片列表" in str(exc)
        else:
            raise AssertionError("全部节点均为空时应抛异常")

    asyncio.run(scenario())


def test_jm_download_zero_images_triggers_fallback_and_clear_error(tmp_path: Path):
    import asyncio
    import threading
    import types as _types

    plugin = build_plugin(tmp_path)
    plugin.jm_client_impl = "api"
    plugin.jm_fallback_client = True

    empty_dir = plugin._user_base_dir("u1", create=True) / "1448634" / "001_1448634"
    empty_dir.mkdir(parents=True)

    class _Album:
        def __len__(self):
            return 1

        def __getitem__(self, i):
            return "p1"

    tried = []
    orig_download = plugin_module.download_album

    def _fake_download_album(album_id, option, **kwargs):
        tried.append(option.impl)
        # 模拟旧版 jmcomic 静默返回 0 图、0 异常
        return (
            _Album(),
            _types.SimpleNamespace(download_failed_image=[], download_failed_photo=[]),
        )

    async def _fake_get_option(user_id=None, impl_override=None):
        return _types.SimpleNamespace(
            impl=impl_override,
            decide_image_save_dir=lambda p: str(empty_dir),
        )

    plugin_module.download_album = _fake_download_album
    try:
        plugin._get_option = _fake_get_option
        ev = _FakeEvent()
        res = asyncio.run(
            plugin._download_and_send(ev, "1448634", False, None, 85, 0, {"cancel": threading.Event()})
        )
    finally:
        plugin_module.download_album = orig_download

    assert res == []
    assert tried == ["api", "html"], f"零图静默完成也必须自动切备用线路重试: {tried}"
    joined = "\n".join(str(x) for x in ev.sent)
    assert "pip install -U jmcomic" in joined and "dir_rule" not in joined, joined


def main() -> int:
    import shutil
    import os
    import time

    base = Path(__file__).resolve().parent / f".tmp_{os.getpid()}_{time.time_ns()}"
    base.mkdir(parents=True, exist_ok=True)

    tests = [
        test_natural_sort,
        test_parse_album_command,
        test_parse_int,
        test_parse_keyword_and_ranking,
        test_pdf_paths,
        test_album_locks_are_reused_without_unbounded_growth,
        test_common_album_root,
        test_collect_images_follows_chapter_order,
        test_fallback_is_conservative,
        test_flatten_alpha,
        test_render_pdf_order_and_resize,
        test_write_zip,
        test_delete_refuses_outside,
        test_split_subcommand,
        test_rand_parsing_and_history,
        test_do_rand_skips_sent,
        test_sent_albums_bookkeeping,
        test_cleanup_expired,
        test_progress_reporter_start,
        test_stop_without_job,
        test_pica_signature_and_headers,
        test_pica_image_url,
        test_parse_chapter_spec,
        test_select_pica_episodes,
        test_parse_pica_tokens,
        test_split_pica_subcommand,
        test_pica_download_writes_zip,
        test_alias_and_keyword_fallback,
        test_cleanup_expired_pica_per_album,
        test_cleanup_counts_pica_albums_not_container,
        test_pdf_cache_keys_are_platform_scoped,
        test_pica_token_reauth,
        test_pica_docs_shapes,
        test_pica_categories_and_lines,
        test_pica_ranking_accepts_list_payload,
        test_pica_login_reports_token,
        test_pica_rand_with_keyword,
        test_alias_roundtrip,
        test_pica_pages_use_episode_order,
        test_private_only_and_allowed_users,
        test_commands_call_stop_event,
        test_sent_albums_persists_pica_keys,
        test_jm_option_dict_and_client_failover,
        test_jm_rand_skips_broken_detail_and_does_not_mark_failed,
        test_render_pdf_skips_corrupted_images,
        test_pica_spec_cache_keys_no_collision,
        test_pica_search_keeps_trailing_digits_in_keyword,
        test_pica_and_jm_alias_on_detail_zip_eps,
        test_pica_channel_failover_and_image_retry,
        test_pica_single_image_failure_does_not_abort_comic,
        test_pica_send_failure_does_not_falsely_downgrade,
        test_clean_non_admin_only_cleans_own_dir,
        test_status_command,
        test_call_jm_fallback_when_build_client_fails,
        test_pica_proxy_normalization_and_token_only_expiry,
        test_jm_rand_uses_collected_candidates_if_later_page_fails,
        test_help_and_stop_enforce_access_control,
        test_pdf_cache_hit_resets_render_skipped,
        test_progress_reporter_handles_unfetched_photo_none_len,
        test_jm_download_partial_failure_triggers_fallback_and_continues,
        test_jm_download_out_of_range_chapter_shows_clear_error,
        test_pica_chapter_timeout_skips_only_that_chapter,
        test_pica_string_code_401_reauth,
        test_jm_option_dir_rule_isolates_multi_chapter_albums,
        test_jm_download_partial_failure_survives_secondary_exception,
        test_jm_chapter_range_zip_only_packs_selected_chapters,
        test_jm_proxy_normalization_and_reload_restore,
        test_pdf_cache_hit_updates_mtime_for_lru_and_send_file_missing,
        test_pica_space_flags_explicit_search_and_expired_alias,
        test_progress_downloader_rotates_domain_on_empty_photo,
        test_jm_download_zero_images_triggers_fallback_and_clear_error,
    ]
    for index, test in enumerate(tests):
        case_dir = base / f"{index:02d}_{test.__name__}"
        case_dir.mkdir()
        test(case_dir)
        print(f"ok  {test.__name__}")
    shutil.rmtree(base, ignore_errors=True)
    print(f"\n{len(tests)} passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
