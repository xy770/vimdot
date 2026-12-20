#!/usr/bin/env python3
"""
Xidian Python OJ 的极简 TUI / Vim 工作流。

它只做这些事：
  - 登录 OJ
  - 用 curses 浏览题目（Vim 风格模式）
  - 把题目描述和 main.py 放进项目目录，用 Vim 打开
  - 运行你自己的代码
  - 显示验证码，手动输入后提交你自己的代码
  - 轮询并显示评测结果

它不会自动生成答案，也不会绕过验证码。
"""

from __future__ import annotations

import argparse
import base64
import curses
import gzip
import hashlib
import html
import io
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from http.cookiejar import LWPCookieJar
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

# 让 curses 的 Esc 不要等 1 秒才返回
os.environ.setdefault("ESCDELAY", "50")

BASE = "https://python.xidian.edu.cn"
DEFAULT_ROOT = Path.home() / "Documents/Python/python_oj"
CONFIG_ROOT = Path(os.environ.get("POJ_CONFIG", Path.home() / ".config/poj/root"))
CACHE = Path(os.environ.get("POJ_CACHE", Path.home() / ".cache/poj"))
CAPTCHA_HOST = os.environ.get("POJ_CAPTCHA_HOST", "127.0.0.1")
CAPTCHA_PORT = int(os.environ.get("POJ_CAPTCHA_PORT", "8765"))
_captcha_server = None
_captcha_thread = None


def _resolve_root() -> Path:
    env = os.environ.get("POJ_ROOT")
    if env:
        return Path(env).expanduser()
    try:
        line = CONFIG_ROOT.read_text(encoding="utf-8").strip()
        if line:
            return Path(line).expanduser()
    except Exception:
        pass
    return DEFAULT_ROOT


def save_root(path: Path) -> Path:
    path = path.expanduser().resolve()
    CONFIG_ROOT.parent.mkdir(parents=True, exist_ok=True)
    CONFIG_ROOT.write_text(str(path) + "\n", encoding="utf-8")
    return path


ROOT = _resolve_root()
COOKIE_FILE = CACHE / "cookies.txt"
USER_FILE = CACHE / "user.txt"
PROBLEMS_CACHE = CACHE / "problems.json"
STATEMENT_CACHE = CACHE / "statements"
PROBLEMS_TTL = 600
STATEMENT_TTL = 24 * 3600

UA = "Mozilla/5.0 (X11; Linux x86_64) poj/1.0"

JUDGE_RESULT = [
    "Pending",
    "Pending Rejudging",
    "Compiling",
    "Running & Judging",
    "Accepted",
    "Presentation Error",
    "Wrong Answer",
    "Time Limit Exceed",
    "Memory Limit Exceed",
    "Output Limit Exceed",
    "Runtime Error",
    "Compile Error",
    "Compile OK",
    "Test Running Done",
    "",
]


# ------------------------------------------------------------
# HTTP
# ------------------------------------------------------------
class Client:
    def __init__(self) -> None:
        CACHE.mkdir(parents=True, exist_ok=True)
        self.jar = LWPCookieJar(str(COOKIE_FILE))
        try:
            self.jar.load(ignore_discard=True, ignore_expires=True)
        except Exception:
            pass
        self.opener = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(self.jar)
        )
        self.opener.addheaders = [
            ("User-Agent", UA),
            ("Accept-Language", "zh-CN,zh;q=0.9,en;q=0.8"),
            ("Accept-Encoding", "identity"),
        ]

    def _save(self) -> None:
        try:
            self.jar.save(ignore_discard=True, ignore_expires=True)
            os.chmod(COOKIE_FILE, 0o600)
        except Exception:
            pass

    def request(self, path: str, data: dict | None = None) -> tuple[str, bytes]:
        url = urllib.parse.urljoin(BASE + "/", path.lstrip("/"))
        body = None
        headers = {}
        if data is not None:
            body = urllib.parse.urlencode(data).encode()
            headers["Content-Type"] = "application/x-www-form-urlencoded"
            headers["Referer"] = BASE + "/"
        req = urllib.request.Request(url, data=body, headers=headers)
        try:
            with self.opener.open(req, timeout=25) as resp:
                raw = resp.read()
                if resp.headers.get("Content-Encoding") == "gzip":
                    raw = gzip.decompress(raw)
                final = resp.geturl()
        except urllib.error.HTTPError as e:
            raw = e.read()
            final = e.geturl()
        finally:
            self._save()
        return final, raw

    def get(self, path: str) -> tuple[str, bytes]:
        return self.request(path)

    def post(self, path: str, data: dict) -> tuple[str, bytes]:
        return self.request(path, data)


# ------------------------------------------------------------
# HTML helpers
# ------------------------------------------------------------
def html_to_text(fragment: str) -> str:
    fragment = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", "", fragment)
    fragment = re.sub(r"(?i)<br\s*/?>", "\n", fragment)
    fragment = re.sub(r"(?i)</(p|div|h\d|li|tr)>", "\n", fragment)
    # 图片：普通图片转成 Markdown 链接；data:image 内嵌大图直接丢弃
    def repl_img(m):
        tag = m.group(0)
        src = re.search(r'''(?is)src\s*=\s*["\']([^"\']+)''', tag)
        if not src:
            return ""
        url = src.group(1).strip()
        if url.startswith("data:"):
            return ""
        url = urllib.parse.urljoin(BASE + "/", url)
        return f"\n![image]({url})\n"

    fragment = re.sub(
        r'''(?is)<img\b(?:[^>"\']+|"[^"]*"|\'[^\']*\')*>''',
        repl_img,
        fragment,
    )
    fragment = re.sub(r'''(?is)data:image/[^\s"\'<>]+''', "", fragment)
    fragment = re.sub(r"(?i)<[^>]+>", "", fragment)
    fragment = html.unescape(fragment)
    # 去掉 OJ 页面里夹带的 bidi/零宽控制字符（U+202A 等），避免 Vim 里看起来乱码/错位
    fragment = "".join(
        ch for ch in fragment
        if ch in "\n\t" or unicodedata.category(ch) not in ("Cf", "Cc")
    )
    fragment = fragment.replace("\xa0", " ")
    lines = [ln.rstrip() for ln in fragment.splitlines()]
    text = "\n".join(lines)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def parse_problem(pid: int, page: str) -> dict:
    title_m = re.search(r"<h3>\s*\d+\s*:\s*(.*?)</h3>", page, re.S | re.I)
    title = html_to_text(title_m.group(1)) if title_m else f"Problem {pid}"
    sections = {}
    aliases = {
        "Description": ["Description", "题目描述"],
        "Input": ["Input", "输入"],
        "Output": ["Output", "输出"],
        "Sample Input": ["Sample Input", "样例输入"],
        "Sample Output": ["Sample Output", "样例输出"],
        "HINT": ["HINT", "Hint", "提示"],
    }
    for name, names in aliases.items():
        for label in names:
            m = re.search(
                rf"<h4>\s*{re.escape(label)}\s*</h4>(.*?)(?=<h4>|<center><!--EndMarkForVirtualJudge|$)",
                page,
                re.S | re.I,
            )
            if m:
                sections[name] = html_to_text(m.group(1))
                break
    return {"id": pid, "title": title, "sections": sections}


def problem_markdown(problem: dict) -> str:
    p = problem
    out = [f"# {p['id']}: {p['title']}", ""]
    s = p["sections"]
    if s.get("Description"):
        out += ["## Description", "", s["Description"], ""]
    if s.get("Input"):
        out += ["## Input", "", s["Input"], ""]
    if s.get("Output"):
        out += ["## Output", "", s["Output"], ""]
    if s.get("Sample Input"):
        out += ["## Sample Input", "", "```text", s["Sample Input"], "```", ""]
    if s.get("Sample Output"):
        out += ["## Sample Output", "", "```text", s["Sample Output"], "```", ""]
    if s.get("HINT"):
        out += ["## Hint", "", s["HINT"], ""]
    out += ["---", "", f"题目链接：{BASE}/problem.php?id={p['id']}", ""]
    return "\n".join(out)


# ------------------------------------------------------------
# Login
# ------------------------------------------------------------
BAD_USER_NAMES = {"", "登录", "登陆", "Login", "login"}


def cached_user() -> str:
    try:
        user = USER_FILE.read_text(encoding="utf-8").strip()
    except Exception:
        user = os.environ.get("POJ_USER", "") or os.environ.get("OJ_USER", "").strip()
    return "" if user in BAD_USER_NAMES else user


def save_user(user: str) -> None:
    if user and user not in BAD_USER_NAMES:
        USER_FILE.write_text(user + "\n", encoding="utf-8")
        try:
            os.chmod(USER_FILE, 0o600)
        except Exception:
            pass


def logged_in_user(client: Client) -> str:
    _, raw = client.get("/template/pyoj/profile.php")
    text = raw.decode("utf-8", "ignore")
    m = re.search(r'getElementById\("profile"\)\.innerHTML="([^"]*)"', text)
    if m:
        name = html.unescape(m.group(1)).strip()
        return "" if name in BAD_USER_NAMES else name
    return ""


def ensure_login(client: Client, force: bool = False) -> str:
    user = cached_user()
    if not force and user and logged_in_user(client) == user:
        return user

    env_user = os.environ.get("POJ_USER", "") or os.environ.get("OJ_USER", "").strip()
    env_pass = os.environ.get("POJ_PASS", "") or os.environ.get("OJ_PASS", "")
    user = env_user or user
    attempts = 1 if env_pass else 3
    last_error = ""

    for attempt in range(attempts):
        if not user:
            try:
                user = input("学号 / 用户名: ").strip()
            except EOFError:
                raise RuntimeError("没有交互终端；请先在终端运行 poj login")

        password = env_pass
        if not password:
            import getpass

            try:
                password = getpass.getpass("密码: ")
            except EOFError:
                raise RuntimeError("没有交互终端；请先在终端运行 poj login")

        if not user or not password:
            last_error = "用户名或密码为空"
        else:
            client.get("/loginpage.php")
            _, raw = client.get("/csrf.php")
            csrf_m = re.search(r'name="csrf"\s+value="([^"]+)"', raw.decode("utf-8", "ignore"))
            if not csrf_m:
                last_error = "拿不到 csrf token"
            else:
                client.post(
                    "/login.php",
                    {
                        "user_id": user,
                        "password": hashlib.md5(password.encode()).hexdigest(),
                        "submit": "",
                        "csrf": csrf_m.group(1),
                    },
                )
                who = logged_in_user(client)
                if who:
                    save_user(who)
                    print(f"✔ 已登录：{who}")
                    return who
                last_error = "登录失败：检查学号/密码"
                print(f"✘ {last_error}")

        if attempt + 1 < attempts:
            print("重试...")

    raise RuntimeError(last_error or "登录失败")


# ------------------------------------------------------------
# Problem list
# ------------------------------------------------------------
def fetch_problems(client: Client) -> list[dict]:
    problems: dict[int, dict] = {}
    login_hint = False
    for page in range(1, 30):
        _, raw = client.get(f"/problemset.php?page={page}")
        text = raw.decode("utf-8", "ignore")
        if "请先登录" in text or "loginpage" in text:
            login_hint = True
        found = 0
        for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", text, re.S | re.I):
            m = re.search(
                r'href=["\']problem\.php\?id=(\d+)["\'][^>]*>(.*?)</a>',
                tr,
                re.S | re.I,
            )
            if not m:
                continue
            pid = int(m.group(1))
            title = html_to_text(m.group(2))
            accepted = bool(re.search(r"btn btn-success'>\s*Y", tr, re.I))
            problems[pid] = {"id": pid, "title": title, "accepted": accepted}
            found += 1
        if found == 0:
            break
    result = sorted(problems.values(), key=lambda x: x["id"])
    if not result and login_hint:
        raise RuntimeError("题目列表需要登录，请先运行 poj login")
    PROBLEMS_CACHE.write_text(
        json.dumps({"time": time.time(), "problems": result}, ensure_ascii=False),
        encoding="utf-8",
    )
    return result


def load_problems(client: Client, refresh: bool = False) -> list[dict]:
    if not refresh and PROBLEMS_CACHE.exists():
        try:
            data = json.loads(PROBLEMS_CACHE.read_text(encoding="utf-8"))
            if data.get("problems") and time.time() - data.get("time", 0) < PROBLEMS_TTL:
                return data["problems"]
        except Exception:
            pass
    return fetch_problems(client)


# ------------------------------------------------------------
# Problem files
# ------------------------------------------------------------
def slugify(title: str) -> str:
    s = re.sub(r"[\\/:*?\"<>|]+", "_", title)
    s = re.sub(r"\s+", " ", s).strip()
    return s[:80] or "problem"


def statement_path(pid: int) -> Path:
    return STATEMENT_CACHE / f"{pid}.md"


def get_statement(client: Client, pid: int, refresh: bool = False) -> dict:
    p = statement_path(pid)
    if not refresh and p.exists() and time.time() - p.stat().st_mtime < STATEMENT_TTL:
        text = p.read_text(encoding="utf-8")
        m = re.search(r"^#\s+\d+:\s*(.*)$", text, re.M)
        return {"id": pid, "title": m.group(1).strip() if m else f"Problem {pid}", "markdown": text}

    final, raw = client.get(f"/problem.php?id={pid}")
    page = raw.decode("utf-8", "ignore")
    if "请先登录" in page or "loginpage" in final:
        ensure_login(client)
        final, raw = client.get(f"/problem.php?id={pid}")
        page = raw.decode("utf-8", "ignore")
        if "请先登录" in page or "loginpage" in final:
            raise RuntimeError("题目页面需要登录，请先运行 poj login")
    problem = parse_problem(pid, page)
    md = problem_markdown(problem)
    STATEMENT_CACHE.mkdir(parents=True, exist_ok=True)
    p.write_text(md, encoding="utf-8")
    problem["markdown"] = md
    return problem


def find_project(pid: int, title: str) -> Path:
    if not ROOT.exists():
        return ROOT / f"{pid}_{slugify(title)}"
    for d in ROOT.iterdir():
        if not d.is_dir():
            continue
        for meta_name in (".poj.json", ".oj.json"):
            meta = d / meta_name
            if meta.exists():
                try:
                    if int(json.loads(meta.read_text(encoding="utf-8")).get("id", -1)) == pid:
                        return d
                except Exception:
                    pass
        if d.name.casefold() == title.casefold():
            return d
        if d.name.startswith(f"{pid}_") or d.name.startswith(f"{pid}-"):
            return d
    return ROOT / f"{pid}_{slugify(title)}"


def ensure_project(client: Client, pid: int) -> Path:
    problem = get_statement(client, pid)
    d = find_project(pid, problem["title"])
    d.mkdir(parents=True, exist_ok=True)
    md_path = d / "problem.md"
    if not md_path.exists():
        md_path.write_text(problem["markdown"], encoding="utf-8")
    meta = {
        "id": pid,
        "title": problem["title"],
        "language": 6,
        "url": f"{BASE}/problem.php?id={pid}",
    }
    (d / ".poj.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    old_meta = d / ".oj.json"
    if old_meta.exists():
        old_meta.unlink()
    main_py = d / "main.py"
    if not main_py.exists():
        main_py.write_text(
            f"# {pid}: {problem['title']}\n"
            "# 写你自己的代码。保存后在 Vim 里按 Space u 提交。\n\n"
            "def main():\n"
            "    pass\n\n\n"
            "if __name__ == '__main__':\n"
            "    main()\n",
            encoding="utf-8",
        )
    return d


def open_in_vim(client: Client, pid: int) -> None:
    d = ensure_project(client, pid)
    vim = os.environ.get("EDITOR") or shutil.which("vim") or "vim"
    cmd = [vim, "-O", "main.py", "problem.md"]
    print(f"打开 {d}")
    subprocess.run(cmd, cwd=d)


# ------------------------------------------------------------
# Captcha display
# ------------------------------------------------------------
KITTY_ID = 1001


def _kitty_supported() -> bool:
    if os.environ.get("TMUX"):
        return False
    term = os.environ.get("TERM", "").lower()
    prog = os.environ.get("TERM_PROGRAM", "").lower()
    return bool(
        os.environ.get("KITTY_WINDOW_ID")
        or "kitty" in term
        or prog in ("wezterm", "ghostty")
    )


def _iterm_supported() -> bool:
    prog = os.environ.get("TERM_PROGRAM", "")
    return prog in ("iTerm.app", "WezTerm") or os.environ.get("LC_TERMINAL") == "iTerm2"


def _load_png(path: Path) -> bytes | None:
    """GIF -> PNG，优先用当前 Python 的 Pillow，否则借系统 Python。"""
    try:
        from PIL import Image

        im = Image.open(path)
        im.seek(0)
        im = im.convert("RGBA")
        buf = io.BytesIO()
        im.save(buf, format="PNG")
        return buf.getvalue()
    except Exception:
        pass
    for py in (sys.executable, "/usr/bin/python3"):
        if not os.path.exists(py):
            continue
        try:
            r = subprocess.run(
                [py, str(Path(__file__).resolve()), "_png", str(path)],
                capture_output=True,
            )
            if r.returncode == 0 and r.stdout:
                return r.stdout
        except Exception:
            pass
    return None


def _kitty_show(png: bytes, cols: int = 40, rows: int = 10) -> None:
    b64 = base64.b64encode(png).decode()
    chunks = [b64[i : i + 4096] for i in range(0, len(b64), 4096)]
    for i, chunk in enumerate(chunks):
        more = 1 if i < len(chunks) - 1 else 0
        if i == 0:
            params = (
                f"f=100,a=T,t=d,c={cols},r={rows},"
                f"i={KITTY_ID},q=2,m={more}"
            )
        else:
            params = f"m={more}"
        sys.stdout.write(f"\x1b_G{params};{chunk}\x1b\\")
    sys.stdout.write("\n" * (rows + 1))
    sys.stdout.flush()


def _kitty_clear() -> None:
    sys.stdout.write(f"\x1b_Ga=d,d=i,i={KITTY_ID},q=2\x1b\\")
    sys.stdout.flush()


def _iterm_show(png: bytes, cols: int = 40, rows: int = 10) -> None:
    b64 = base64.b64encode(png).decode()
    sys.stdout.write(
        f"\x1b]1337;File=inline=1;width={cols};height={rows};"
        f"preserveAspectRatio=1:{b64}\x07\n"
    )
    sys.stdout.write("\n" * (rows + 1))
    sys.stdout.flush()


def clear_captcha() -> None:
    if _kitty_supported():
        _kitty_clear()


def render_captcha_ansi(path: Path, width: int = 72) -> bool:
    """用 ANSI 真彩色半块字符在终端里画验证码。"""
    try:
        from PIL import Image, ImageEnhance
    except Exception:
        return False
    try:
        im = Image.open(path).convert("RGB")
        w, h = im.size
        height_px = max(2, int(h * width / w))
        if height_px % 2:
            height_px += 1
        resample = getattr(Image, "Resampling", Image).LANCZOS
        im = im.resize((width, height_px), resample)
        im = ImageEnhance.Contrast(im).enhance(1.25)
        px = im.load()
        lines = []
        for y in range(0, height_px, 2):
            line = []
            for x in range(width):
                r1, g1, b1 = px[x, y]
                if y + 1 < height_px:
                    r2, g2, b2 = px[x, y + 1]
                else:
                    r2, g2, b2 = r1, g1, b1
                line.append(
                    f"\x1b[38;2;{r1};{g1};{b1}m"
                    f"\x1b[48;2;{r2};{g2};{b2}m▀"
                )
            lines.append("".join(line) + "\x1b[0m")
        print("\n".join(lines))
        return True
    except Exception:
        return False


CAPTCHA_PAGE = """<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>POJ 验证码</title>
<style>
body{margin:0;min-height:100vh;display:flex;align-items:center;justify-content:center;
background:#f5f0fa;font-family:system-ui,sans-serif;color:#1c1b1f}
.card{padding:24px;border-radius:28px;background:#fffbfe;text-align:center;
box-shadow:0 8px 24px rgba(103,80,164,.18)}
h2{margin:0 0 16px;color:#6750a4;font-weight:600}
img{width:min(86vw,680px);height:auto;background:#fff;border-radius:16px;
padding:12px;box-shadow:0 2px 8px rgba(0,0,0,.12)}
p{color:#49454f;font-size:14px;margin:14px 0 0}
</style></head>
<body><div class="card"><h2>POJ 验证码</h2>
<img id="img" src="/image" alt="验证码">
<p>自动刷新；在 Termux 的 poj submit 提示里输入验证码。</p></div>
<script>setInterval(function(){document.getElementById('img').src='/image?t='+Date.now()},600)</script>
</body></html>""".encode("utf-8")


def _start_captcha_server(image: Path) -> None:
    global _captcha_server, _captcha_thread
    if _captcha_server is not None:
        return

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            pass

        def _send(self, code: int, body: bytes, content_type: str):
            self.send_response(code)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store, no-cache, must-revalidate")
            self.send_header("Pragma", "no-cache")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            path = urllib.parse.urlsplit(self.path).path
            if path in ("/image", "/image.gif", "/vcode.gif"):
                try:
                    data = image.read_bytes()
                except FileNotFoundError:
                    self._send(404, b"not found", "text/plain; charset=utf-8")
                    return
                ctype = "image/gif" if data[:6] in (b"GIF87a", b"GIF89a") else "image/png"
                self._send(200, data, ctype)
            elif path == "/status":
                body = ('{"exists":%s}' % ("true" if image.exists() else "false")).encode()
                self._send(200, body, "application/json")
            elif path in ("/", "/index.html"):
                self._send(200, CAPTCHA_PAGE, "text/html; charset=utf-8")
            else:
                self._send(404, b"not found", "text/plain; charset=utf-8")

    try:
        httpd = ThreadingHTTPServer((CAPTCHA_HOST, CAPTCHA_PORT), Handler)
    except OSError:
        print(f"验证码服务已在运行：http://{CAPTCHA_HOST}:{CAPTCHA_PORT}/")
        return
    _captcha_server = httpd
    _captcha_thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    _captcha_thread.start()
    print(f"✔ 验证码服务：http://{CAPTCHA_HOST}:{CAPTCHA_PORT}/")


def _stop_captcha_server() -> None:
    global _captcha_server, _captcha_thread
    srv = _captcha_server
    _captcha_server = None
    _captcha_thread = None
    if srv is None:
        return
    try:
        srv.shutdown()
    except Exception:
        pass
    try:
        srv.server_close()
    except Exception:
        pass


def show_captcha(path: Path) -> None:
    _start_captcha_server(path)
    print(f"验证码图片：{path}")
    if os.environ.get("TERMUX_VERSION") or os.environ.get("POJ_WEB") == "1":
        print(f"App / 浏览器：http://{CAPTCHA_HOST}:{CAPTCHA_PORT}/")

    # 1. kitty / WezTerm / Ghostty：真正的终端图形协议
    if _kitty_supported() or _iterm_supported():
        png = _load_png(path)
        if png:
            if _kitty_supported():
                _kitty_show(png)
            else:
                _iterm_show(png)
            return

    # 2. timg / viu：它们会自动选择 kitty/sixel/iterm2
    for cmd in (
        ["timg", "-g", "40x10", str(path)],
        ["viu", "-w", "40", "-h", "10", str(path)],
    ):
        if shutil.which(cmd[0]):
            try:
                subprocess.run(cmd, check=False)
                return
            except Exception:
                pass

    # 3. chafa
    if shutil.which("chafa"):
        try:
            subprocess.run(
                ["chafa", "--format=symbols", "--size=40x12", str(path)],
                check=False,
            )
            return
        except Exception:
            pass

    # 4. 图形查看器（清楚，但会弹窗）
    for cmd in ("imv", "xdg-open"):
        if shutil.which(cmd):
            try:
                subprocess.Popen(
                    [cmd, str(path)],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
                print(f"已用 {cmd} 打开，看图后在这里输入。")
                return
            except Exception:
                pass

    # 5. 最后才是纯文本回退
    sys_py = "/usr/bin/python3"
    if sys_py != sys.executable and os.path.exists(sys_py):
        try:
            rc = subprocess.run(
                [sys_py, str(Path(__file__).resolve()), "_captcha", str(path)],
                check=False,
            )
            if rc.returncode == 0:
                return
        except Exception:
            pass
    if render_captcha_ansi(path):
        return
    if shutil.which("img2txt"):
        subprocess.run(["img2txt", "-W", "72", "-H", "28", "-d", "none", "-f", "ansi", str(path)])
        return

    print("没有终端图片工具；请手动打开上面的图片文件。")


# ------------------------------------------------------------
# Submit / judge
# ------------------------------------------------------------
def project_meta(file: Path) -> dict:
    d = file.resolve().parent
    for parent in [d, *d.parents]:
        for meta_name in (".poj.json", ".oj.json"):
            meta = parent / meta_name
            if meta.exists():
                try:
                    return json.loads(meta.read_text(encoding="utf-8"))
                except Exception:
                    break
    raise RuntimeError(f"找不到 .poj.json：{file}（请用 poj open <题号> 创建项目）")


def ensure_session(client: Client) -> str:
    try:
        return ensure_login(client)
    except Exception as e:
        raise RuntimeError(str(e))


def submit_file(client: Client, file: Path, encoded: bool = False) -> None:
    meta = project_meta(file)
    pid = int(meta["id"])
    user = ensure_session(client)
    source = file.read_text(encoding="utf-8")
    if "写你自己的代码" in source:
        raise RuntimeError("当前还是模板，先用 Space r 写/运行代码再提交")

    for _ in range(3):
        _, raw = client.get("/vcode.php")
        captcha = CACHE / "vcode.gif"
        captcha.write_bytes(raw)
        show_captcha(captcha)
        try:
            code = input("验证码（直接回车重试，Ctrl-C 取消）: ").strip()
        finally:
            clear_captcha()
            _stop_captcha_server()
        if not code:
            continue

        if encoded:
            data = {
                "id": str(pid),
                "language": "6",
                "source": base64.b64encode(source.encode("utf-8")).decode(),
                "vcode": code,
                "encoded_submit": "reverse",
            }
        else:
            data = {
                "id": str(pid),
                "language": "6",
                "source": source,
                "vcode": code,
                "reverse2": "reverse",
            }

        try:
            final, raw = client.post("/submit.php", data)
        except Exception:
            final, raw = "", b""

        if "status.php" not in final and not encoded:
            # 机房 WAF 有时会重置普通 POST，改用 Encoded Submit 再试一次
            try:
                print("普通提交未成功，改用 Encoded Submit 重试...")
                data = {
                    "id": str(pid),
                    "language": "6",
                    "source": base64.b64encode(source.encode("utf-8")).decode(),
                    "vcode": code,
                    "encoded_submit": "reverse",
                }
                final, raw = client.post("/submit.php", data)
            except Exception:
                pass
        if "status.php" in final:
            print("✔ 提交成功，等待评测...")
            result = show_latest_result(client, user, pid)
            if result == "Accepted":
                git_auto_commit_push(pid, str(meta.get("title", "")), result)
            return

        text = html_to_text(raw.decode("utf-8", "ignore"))
        if "Login" in text and "登录" in text:
            print("✘ 登录失效，请重新运行")
        else:
            print("✘ 提交失败（验证码错误或被拒绝）。")
    print("✘ 连续失败，退出。")


def parse_status_rows(page: str) -> list[dict]:
    rows = []
    for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", page, re.S | re.I):
        cells = [html_to_text(x) for x in re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S | re.I)]
        if len(cells) >= 6 and re.fullmatch(r"\d+", cells[0] or ""):
            rows.append(
                {
                    "sid": cells[0],
                    "user": cells[1],
                    "problem": cells[2],
                    "result": cells[3],
                    "memory": cells[4],
                    "time": cells[5],
                }
            )
    return rows


def fetch_error_text(client: Client, sid: str, code: int) -> str:
    endpoint = "ceinfo.php" if code == 11 else "reinfo.php"
    _, raw = client.get(f"/{endpoint}?sid={sid}")
    page = raw.decode("utf-8", "ignore")
    m = re.search(r"<pre[^>]*>(.*?)</pre>", page, re.S | re.I)
    if not m:
        return ""
    text = m.group(1)
    text = re.sub(r"<[^>]+>", "", text)
    return html.unescape(text).strip()


def show_latest_result(client: Client, user: str, pid: int) -> str | None:
    _, raw = client.get(f"/status.php?user_id={urllib.parse.quote(user)}")
    rows = parse_status_rows(raw.decode("utf-8", "ignore"))
    row = next((r for r in rows if r["problem"] == str(pid)), None)
    if not row:
        print(f"打开状态页查看：{BASE}/status.php?user_id={user}")
        return None

    sid = row["sid"]
    print(f"RunID {sid}")
    for _ in range(40):
        _, raw = client.get(f"/status-ajax.php?solution_id={sid}")
        text = raw.decode("utf-8", "ignore").strip()
        parts = text.split(",")
        try:
            code = int(parts[0])
            memory = parts[1] if len(parts) > 1 else "?"
            ms = parts[2] if len(parts) > 2 else "?"
        except Exception:
            time.sleep(1)
            continue
        name = JUDGE_RESULT[code] if 0 <= code < len(JUDGE_RESULT) else str(code)
        print(f"\r{name}  Memory:{memory}kb  Time:{ms}ms", end="", flush=True)
        if code >= 4:
            print()
            # 重新取状态页，拿到带百分比的中文结果
            _, raw2 = client.get(f"/status.php?user_id={urllib.parse.quote(user)}")
            rows2 = parse_status_rows(raw2.decode("utf-8", "ignore"))
            latest = next((r for r in rows2 if r["sid"] == sid), None)
            result_text = latest["result"] if latest and latest["result"] else name
            print(f"结果：{result_text}  Memory:{memory}kb  Time:{ms}ms")
            if code != 4:
                detail = fetch_error_text(client, sid, code)
                if detail:
                    print("\n---- 评测详情 ----")
                    print(detail)
                    print("------------------")
                print(f"完整页面：{BASE}/reinfo.php?sid={sid}")
            return name
        time.sleep(1)
    print(f"\n还在评测，打开：{BASE}/status.php?user_id={user}")
    return None

def git_auto_commit_push(pid: int | None = None, title: str = "", result: str = "sync") -> None:
    """Accepted 后自动 git add/commit/push；失败只警告，不影响评测结果。"""
    if os.environ.get("POJ_GIT", "1") == "0":
        return
    if not (ROOT / ".git").exists():
        return

    def run(*args: str, timeout: int = 60):
        return subprocess.run(
            ["git", "-C", str(ROOT), *args],
            capture_output=True,
            text=True,
            timeout=timeout,
        )

    try:
        added = run("add", "-A")
        if added.returncode != 0:
            print(f"⚠ git add 失败：{added.stderr.strip()}")
            return

        status = run("status", "--porcelain")
        if status.returncode != 0:
            print(f"⚠ git status 失败：{status.stderr.strip()}")
            return

        if not status.stdout.strip():
            pushed = run("push", "-u", "origin", "HEAD")
            if pushed.returncode == 0:
                print("✔ git 已同步（没有新改动）")
            else:
                print(f"⚠ git push 失败：{pushed.stderr.strip()}")
            return

        msg = f"poj: {pid} {title} {result}".strip() if pid else "poj: sync"
        committed = run("commit", "-m", msg)
        if committed.returncode != 0:
            print(f"⚠ git commit 失败：{committed.stderr.strip() or committed.stdout.strip()}")
            return

        pushed = run("push", "-u", "origin", "HEAD")
        if pushed.returncode != 0:
            print(f"⚠ git push 失败：{pushed.stderr.strip()}")
            print("  稍后可运行：poj sync")
            return
        print(f"✔ 已自动提交并推送：{msg}")
    except subprocess.TimeoutExpired:
        print("⚠ git 操作超时；稍后可运行 poj sync")
    except Exception as e:
        print(f"⚠ git 操作失败：{e}")


def doctor() -> int:
    print("poj doctor")
    print(f"python: {sys.executable} {sys.version.split()[0]}")
    print(f"script: {Path(__file__).resolve()}")
    print(f"root:   {ROOT} {'(exists)' if ROOT.exists() else '(missing)'}")
    if (ROOT / ".git").exists():
        remote = subprocess.run(
            ["git", "-C", str(ROOT), "remote", "get-url", "origin"],
            capture_output=True,
            text=True,
        )
        print(f"git:    origin={remote.stdout.strip() or '(none)'}")
    else:
        print("git:    no .git")
    print(f"cache:  {CACHE}")
    print(f"user:   {cached_user() or '(none)'}")
    client = Client()
    who = logged_in_user(client)
    print(f"cookie: {who or '过期/未登录'}")
    try:
        problems = fetch_problems(client)
        print(f"problems: {len(problems)}")
    except Exception as e:
        print(f"problems: ERROR: {e}")
    return 0


# ------------------------------------------------------------
# TUI
# ------------------------------------------------------------
def _dw(s: str) -> int:
    return sum(2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1 for ch in s)


def _curs_set(n: int) -> None:
    try:
        curses.curs_set(n)
    except curses.error:
        pass


def _fit(s: str, width: int) -> str:
    if width <= 0:
        return ""
    out = []
    used = 0
    for ch in s:
        w = 2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1
        if used + w > width:
            break
        out.append(ch)
        used += w
    return "".join(out) + " " * max(0, width - used)


class PojTUI:
    """一个很小的、Vim 风格的 curses 题目列表。"""

    def __init__(self, client: Client, problems: list[dict]) -> None:
        self.client = client
        self.all = problems
        self.filter = ""
        self.mode = "NORMAL"
        self.idx = 0
        self.top = 0
        self.visual_start = None
        self.message = ""
        self.input = ""
        self.prev_filter = ""
        self.pending_z = False
        self.running = True
        self.user = cached_user()

    def visible(self) -> list[dict]:
        q = self.filter.casefold()
        if not q:
            return self.all
        return [
            p
            for p in self.all
            if q in str(p["id"]) or q in p["title"].casefold()
        ]

    def draw(self, stdscr) -> None:
        h, w = stdscr.getmaxyx()
        vis = self.visible()
        if vis:
            self.idx = max(0, min(self.idx, len(vis) - 1))
        else:
            self.idx = 0
        stdscr.erase()

        user = self.user or "未登录"
        head = f" poj  {user}  {len(vis)}/{len(self.all)} "
        stdscr.addstr(0, 0, _fit(head, w - 1), curses.A_REVERSE)

        list_h = max(1, h - 3)
        if self.idx < self.top:
            self.top = self.idx
        if self.idx >= self.top + list_h:
            self.top = self.idx - list_h + 1
        # 允许 zz 居中最后几题时在下方留空行（类似 Vim 的 ~ 行）
        self.top = max(0, min(self.top, max(0, len(vis) - 1)))

        a = b = -1
        if self.visual_start is not None:
            a, b = sorted((self.visual_start, self.idx))

        for row in range(list_h):
            i = self.top + row
            if i >= len(vis):
                break
            p = vis[i]
            mark = "✓" if p["accepted"] else " "
            line = f"{p['id']:>5}  {mark}  {p['title']}"
            attr = curses.A_NORMAL
            if self.visual_start is not None and a <= i <= b:
                attr |= curses.A_REVERSE
            if i == self.idx:
                attr |= curses.A_STANDOUT
            stdscr.addstr(1 + row, 0, _fit(line, w - 1), attr)

        mode = f"-- {self.mode} --"
        extra = ""
        if self.mode == "VISUAL" and self.visual_start is not None:
            extra = f"  {abs(self.idx - self.visual_start) + 1} selected"
        filt = f"  /{self.filter}" if self.filter else ""
        if self.mode == "INSERT":
            hint = "输入过滤  Enter 应用  Esc 取消"
        elif self.mode == "VISUAL":
            hint = "j/k 扩展  zz 居中  Enter 打开选中  d 批量准备  Esc 取消"
        elif self.mode == "COMMAND":
            hint = "Enter 执行  Esc 取消  :q 退出  :help 帮助"
        else:
            hint = "j/k 移动  / 搜索  }/{ 未写题  zz 居中  Enter 打开  s 提交  v 可视  : 命令  q 退出"
        status = f"{mode}{extra}{filt}  {hint}"
        stdscr.addstr(h - 2, 0, _fit(status, w - 1), curses.A_REVERSE)

        if self.mode in ("INSERT", "COMMAND"):
            prompt = "/" if self.mode == "INSERT" else ":"
            line = prompt + self.input
            stdscr.addstr(h - 1, 0, _fit(line, w - 1))
            _curs_set(1)
            stdscr.move(h - 1, min(_dw(line), w - 2))
        else:
            stdscr.addstr(h - 1, 0, _fit(self.message, w - 1))
            _curs_set(0)
        stdscr.refresh()

    def suspend(self) -> None:
        curses.def_prog_mode()
        curses.endwin()

    def resume(self, stdscr) -> None:
        curses.reset_prog_mode()
        stdscr.refresh()

    def external(self, stdscr, func) -> None:
        self.suspend()
        try:
            func()
        finally:
            self.resume(stdscr)

    def open(self, stdscr, pid: int) -> None:
        def action():
            d = ensure_project(self.client, pid)
            vim = os.environ.get("EDITOR") or shutil.which("vim") or "vim"
            print(f"打开 {d}")
            subprocess.run([vim, "-O", "main.py", "problem.md"], cwd=d)

        self.external(stdscr, action)
        self.message = f"已返回：{pid}"

    def open_many(self, stdscr, start: int, end: int) -> None:
        vis = self.visible()
        a, b = sorted((start, end))
        a = max(0, a)
        b = min(len(vis) - 1, b)
        for i in range(a, b + 1):
            self.open(stdscr, vis[i]["id"])
        self.message = f"已打开 {b - a + 1} 题"

    def submit(self, stdscr, pid: int) -> None:
        def action():
            d = ensure_project(self.client, pid)
            main_py = d / "main.py"
            try:
                if "写你自己的代码" in main_py.read_text(encoding="utf-8"):
                    print("还没有代码，先打开 Vim 写。")
                    vim = os.environ.get("EDITOR") or shutil.which("vim") or "vim"
                    subprocess.run([vim, "-O", "main.py", "problem.md"], cwd=d)
                    return
            except FileNotFoundError:
                pass
            try:
                submit_file(self.client, main_py)
            except Exception as e:
                print(f"✘ {e}")
            input("\n按回车返回 poj...")

        self.external(stdscr, action)
        self.message = f"提交完成：{pid}"

    def login(self, stdscr) -> None:
        def action():
            try:
                ensure_login(self.client, force=True)
            except Exception as e:
                print(f"✘ {e}")
            input("\n按回车返回 poj...")

        self.external(stdscr, action)
        self.user = cached_user()
        self.message = "登录状态已更新"

    def logout(self, stdscr) -> None:
        for f in (COOKIE_FILE, USER_FILE):
            try:
                f.unlink()
            except FileNotFoundError:
                pass
        self.user = ""
        self.message = "已退出登录"

    def refresh(self, stdscr) -> None:
        self.message = "刷新中..."
        self.draw(stdscr)
        try:
            self.all = load_problems(self.client, refresh=True)
            self.message = f"已刷新：{len(self.all)} 题"
        except Exception as e:
            self.message = f"刷新失败：{e}"
        self.idx = 0
        self.top = 0

    def materialize(self, stdscr, start: int, end: int) -> None:
        vis = self.visible()
        a, b = sorted((start, end))
        a = max(0, a)
        b = min(len(vis) - 1, b)

        def action():
            for i in range(a, b + 1):
                p = vis[i]
                try:
                    d = ensure_project(self.client, p["id"])
                    print(f"✔ {p['id']} {d}")
                except Exception as e:
                    print(f"✘ {p['id']} {e}")
            input("\n按回车返回 poj...")

        self.external(stdscr, action)
        self.message = f"已准备 {b - a + 1} 题"

    def help(self, stdscr) -> None:
        h, w = stdscr.getmaxyx()
        lines = [
            "poj — Vim 风格按键",
            "",
            "NORMAL",
            "  j/k          上下移动",
            "  g/G          顶部/底部",
            "  } / {        下一个 / 上一个未写题目",
            "  zz           当前题目居中",
            "  Ctrl-D/U     半页",
            "  Ctrl-F/B     整页",
            "  Enter / o    用 Vim 打开",
            "  s            提交当前题",
            "  /            搜索（进入 INSERT）",
            "  i/a          编辑过滤（进入 INSERT）",
            "  v            可视选择",
            "  :            命令行（:q 退出）",
            "  r            刷新题目",
            "  q            退出",
            "",
            "INSERT",
            "  输入过滤，Enter 应用，Esc 取消",
            "",
            "VISUAL",
            "  j/k 扩展选择，zz 居中，Enter 依次打开选中题，d 批量准备，Esc 取消",
            "",
            "COMMAND",
            "  :q / :q!     退出",
            "  :r           刷新",
            "  :e [id]      打开",
            "  :s [id]      提交",
            "  :login       登录",
            "  :logout      退出登录",
            "  :filter X    过滤",
            "  :clear       清空过滤",
        ]
        height = min(len(lines) + 2, max(6, h))
        width = min(max(_dw(x) for x in lines) + 4, max(20, w))
        win = curses.newwin(height, width, 1, 1)
        win.erase()
        win.box()
        for i, line in enumerate(lines[: height - 2]):
            win.addstr(1 + i, 2, _fit(line, width - 4))
        win.addstr(height - 1, 2, "按任意键返回")
        win.refresh()
        win.get_wch()
        stdscr.refresh()

    def _is_written(self, p: dict) -> bool:
        # 题库里打了 ✓ 的题，说明 OJ 上已经 Accepted；即使本地还没同步代码也算写过
        if p.get("accepted"):
            return True
        d = find_project(p["id"], p["title"])
        main_py = d / "main.py"
        try:
            text = main_py.read_text(encoding="utf-8")
        except Exception:
            return False
        return "写你自己的代码" not in text

    def _jump_unwritten(self, vis: list[dict], direction: int) -> None:
        i = self.idx + direction
        while 0 <= i < len(vis):
            if not self._is_written(vis[i]):
                self.idx = i
                self.message = (
                    f"{'下一个' if direction > 0 else '上一个'}未写题目："
                    f"{vis[i]['id']} {vis[i]['title']}"
                )
                return
            i += direction
        self.message = "没有更多未写的题目"

    def _center_current(self, stdscr) -> None:
        vis = self.visible()
        if not vis:
            return
        list_h = max(1, stdscr.getmaxyx()[0] - 3)
        self.top = max(0, self.idx - list_h // 2)
        self.message = ""

    def handle_normal(self, stdscr, ch) -> None:
        vis = self.visible()
        if self.pending_z:
            self.pending_z = False
            if ch == "z":
                self._center_current(stdscr)
            return
        if ch == "z":
            self.pending_z = True
            return
        step = max(1, (stdscr.getmaxyx()[0] - 3) // 2)
        if ch in ("j", curses.KEY_DOWN):
            self.idx += 1
        elif ch in ("k", curses.KEY_UP):
            self.idx -= 1
        elif ch == "g":
            self.idx = 0
        elif ch == "G":
            self.idx = max(0, len(vis) - 1)
        elif ch == "}":
            self._jump_unwritten(vis, 1)
        elif ch == "{":
            self._jump_unwritten(vis, -1)
        elif ch == "\x04" or ch == curses.KEY_NPAGE:
            self.idx += step
        elif ch == "\x15":
            self.idx -= step
        elif ch == "\x06":
            self.idx += step * 2
        elif ch == "\x02":
            self.idx -= step * 2
        elif ch in ("\n", "\r", curses.KEY_ENTER, "o"):
            if vis:
                self.open(stdscr, vis[self.idx]["id"])
        elif ch == "s":
            if vis:
                self.submit(stdscr, vis[self.idx]["id"])
        elif ch == "/":
            self.prev_filter = self.filter
            self.filter = ""
            self.input = ""
            self.mode = "INSERT"
        elif ch in ("i", "a"):
            self.prev_filter = self.filter
            self.input = self.filter
            self.mode = "INSERT"
        elif ch == "v":
            self.mode = "VISUAL"
            self.visual_start = self.idx
            self.message = ""
        elif ch == ":":
            self.mode = "COMMAND"
            self.input = ""
            self.message = ""
        elif ch == "?":
            self.help(stdscr)
        elif ch == "r":
            self.refresh(stdscr)
        elif ch == "q":
            self.running = False
        elif ch == "\x0c":
            self.filter = ""
            self.idx = 0
        else:
            self.message = ""
        if vis:
            self.idx = max(0, min(self.idx, len(vis) - 1))

    def handle_insert(self, stdscr, ch) -> None:
        if ch in ("\n", "\r", curses.KEY_ENTER):
            self.mode = "NORMAL"
            self.idx = 0
        elif ch in ("\x1b",):
            self.filter = self.prev_filter
            self.mode = "NORMAL"
            self.idx = 0
        elif ch in ("\x7f", "\b", curses.KEY_BACKSPACE):
            self.input = self.input[:-1]
            self.filter = self.input
        elif ch == "\x15":
            self.input = ""
            self.filter = ""
        elif ch == "\x17":
            self.input = self.input.rstrip()
            self.input = self.input[: self.input.rfind(" ") + 1]
            self.filter = self.input
        elif isinstance(ch, str) and ch.isprintable():
            self.input += ch
            self.filter = self.input

    def handle_visual(self, stdscr, ch) -> None:
        vis = self.visible()
        if self.pending_z:
            self.pending_z = False
            if ch == "z":
                self._center_current(stdscr)
            return
        if ch == "z":
            self.pending_z = True
            return
        if ch in ("j", curses.KEY_DOWN):
            self.idx += 1
        elif ch in ("k", curses.KEY_UP):
            self.idx -= 1
        elif ch == "g":
            self.idx = 0
        elif ch == "G":
            self.idx = max(0, len(vis) - 1)
        elif ch == "}":
            self._jump_unwritten(vis, 1)
        elif ch == "{":
            self._jump_unwritten(vis, -1)
        elif ch in ("\n", "\r", curses.KEY_ENTER):
            self.open_many(stdscr, self.visual_start, self.idx)
            self.mode = "NORMAL"
            self.visual_start = None
        elif ch == "d":
            self.materialize(stdscr, self.visual_start, self.idx)
            self.mode = "NORMAL"
            self.visual_start = None
        elif ch in ("\x1b", "v"):
            self.mode = "NORMAL"
            self.visual_start = None
        if vis:
            self.idx = max(0, min(self.idx, len(vis) - 1))

    def handle_command(self, stdscr, ch) -> None:
        if ch in ("\n", "\r", curses.KEY_ENTER):
            cmd = self.input.strip()
            self.mode = "NORMAL"
            self.input = ""
            self.run_command(stdscr, cmd)
        elif ch in ("\x1b",):
            self.mode = "NORMAL"
            self.input = ""
        elif ch in ("\x7f", "\b", curses.KEY_BACKSPACE):
            self.input = self.input[:-1]
        elif ch == "\x15":
            self.input = ""
        elif isinstance(ch, str) and ch.isprintable():
            self.input += ch

    def run_command(self, stdscr, cmd: str) -> None:
        vis = self.visible()
        if cmd in ("q", "q!", "quit", "quit!"):
            self.running = False
        elif cmd in ("r", "refresh"):
            self.refresh(stdscr)
        elif cmd.startswith("e"):
            parts = cmd.split()
            pid = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else (vis[self.idx]["id"] if vis else None)
            if pid:
                self.open(stdscr, pid)
        elif cmd.startswith("s"):
            parts = cmd.split()
            pid = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else (vis[self.idx]["id"] if vis else None)
            if pid:
                self.submit(stdscr, pid)
        elif cmd == "login":
            self.login(stdscr)
        elif cmd == "logout":
            self.logout(stdscr)
        elif cmd.startswith("filter "):
            self.filter = cmd[7:]
            self.idx = 0
        elif cmd == "clear":
            self.filter = ""
            self.idx = 0
        elif cmd in ("help", "?"):
            self.help(stdscr)
        else:
            self.message = f"未知命令：{cmd}"

    def run(self, stdscr) -> None:
        _curs_set(0)
        stdscr.keypad(True)
        try:
            curses.set_escdelay(50)
        except Exception:
            pass
        try:
            curses.start_color()
            curses.use_default_colors()
        except Exception:
            pass
        while self.running:
            self.draw(stdscr)
            try:
                ch = stdscr.get_wch()
            except curses.error:
                continue
            if ch == curses.KEY_RESIZE:
                continue
            if self.mode == "NORMAL":
                self.handle_normal(stdscr, ch)
            elif self.mode == "INSERT":
                self.handle_insert(stdscr, ch)
            elif self.mode == "VISUAL":
                self.handle_visual(stdscr, ch)
            elif self.mode == "COMMAND":
                self.handle_command(stdscr, ch)


def tui(client: Client, refresh: bool = False) -> None:
    try:
        ensure_login(client)
    except Exception as e:
        print(f"✘ 需要登录：{e}")
        print("  运行：poj login")
        return
    problems = load_problems(client, refresh=refresh)
    if not problems:
        print("题目列表为空；请检查登录状态或网络")
        return
    app = PojTUI(client, problems)
    curses.wrapper(app.run)


# ------------------------------------------------------------
# CLI
# ------------------------------------------------------------
def main() -> int:
    global ROOT
    parser = argparse.ArgumentParser(prog="poj", description="Xidian Python OJ TUI")
    parser.add_argument("--refresh", action="store_true", help="刷新题目列表")
    sub = parser.add_subparsers(dest="cmd")

    p_open = sub.add_parser("open", help="用 Vim 打开题目")
    p_open.add_argument("id", type=int)

    p_prev = sub.add_parser("preview", help="打印题目描述")
    p_prev.add_argument("id", type=int)

    p_sub = sub.add_parser("submit", help="提交当前文件")
    p_sub.add_argument("file", nargs="?", default="main.py")
    p_sub.add_argument("--encoded", action="store_true", help="使用 Encoded Submit")

    p_sid = sub.add_parser("submit-id", help="提交某题项目的 main.py")
    p_sid.add_argument("id", type=int)

    sub.add_parser("status", help="查看最近提交")
    sub.add_parser("login", help="重新登录")
    sub.add_parser("logout", help="删除登录 cookie")
    sub.add_parser("refresh", help="刷新题目缓存")
    sub.add_parser("sync", help="git add/commit/push 当前工作区")
    sub.add_parser("doctor", help="自检登录 / 工作区 / 题库")
    p_root = sub.add_parser("root", help="查看/设置 poj 工作区")
    p_root.add_argument("path", nargs="?")

    p_cap = sub.add_parser("_captcha", help=argparse.SUPPRESS)
    p_cap.add_argument("path")

    p_png = sub.add_parser("_png", help=argparse.SUPPRESS)
    p_png.add_argument("path")

    args = parser.parse_args()
    client = Client()
    CACHE.mkdir(parents=True, exist_ok=True)
    STATEMENT_CACHE.mkdir(parents=True, exist_ok=True)
    if args.cmd != "root":
        ROOT.mkdir(parents=True, exist_ok=True)

    try:
        if args.cmd in (None, "tui"):
            tui(client, refresh=args.refresh)
        elif args.cmd == "preview":
            p = get_statement(client, args.id)
            print(p["markdown"])
        elif args.cmd == "open":
            open_in_vim(client, args.id)
        elif args.cmd == "submit":
            submit_file(client, Path(args.file), encoded=args.encoded)
        elif args.cmd == "submit-id":
            d = ensure_project(client, args.id)
            main_py = d / "main.py"
            try:
                if "写你自己的代码" in main_py.read_text(encoding="utf-8"):
                    print("还没有代码，先用 Vim 打开...")
                    open_in_vim(client, args.id)
                    return 0
            except FileNotFoundError:
                open_in_vim(client, args.id)
                return 0
            submit_file(client, main_py)
        elif args.cmd == "status":
            user = ensure_session(client)
            _, raw = client.get(f"/status.php?user_id={urllib.parse.quote(user)}")
            for row in parse_status_rows(raw.decode("utf-8", "ignore"))[:10]:
                print(
                    f"{row['sid']:>7}  {row['problem']:>5}  "
                    f"{row['result']}  {row['memory']}  {row['time']}"
                )
        elif args.cmd == "login":
            ensure_login(client, force=True)
        elif args.cmd == "logout":
            for f in (COOKIE_FILE, USER_FILE):
                try:
                    f.unlink()
                except FileNotFoundError:
                    pass
            print("✔ 已退出")
        elif args.cmd == "refresh":
            PROBLEMS_CACHE.unlink(missing_ok=True)
            print("✔ 题目缓存已清理")
        elif args.cmd == "sync":
            git_auto_commit_push(None)
        elif args.cmd == "doctor":
            return doctor()
        elif args.cmd == "root":
            if args.path:
                ROOT = save_root(Path(args.path))
                print(f"✔ poj 工作区: {ROOT}")
            else:
                print(ROOT)
        elif args.cmd == "_captcha":
            return 0 if render_captcha_ansi(Path(args.path)) else 1
        elif args.cmd == "_png":
            from PIL import Image

            im = Image.open(args.path)
            im.seek(0)
            im = im.convert("RGBA")
            buf = io.BytesIO()
            im.save(buf, format="PNG")
            sys.stdout.buffer.write(buf.getvalue())
            return 0
        else:
            parser.print_help()
    except KeyboardInterrupt:
        print("\n已取消")
        return 130
    except Exception as e:
        print(f"✘ {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
