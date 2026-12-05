#!/usr/bin/env python3
"""
Xidian Python OJ 的极简 TUI / Vim 工作流。

它只做这些事：
  - 登录 OJ
  - 用 fzf 浏览题目
  - 把题目描述和 main.py 放进项目目录，用 Vim 打开
  - 运行你自己的代码
  - 显示验证码，手动输入后提交你自己的代码
  - 轮询并显示评测结果

它不会自动生成答案，也不会绕过验证码。
"""

from __future__ import annotations

import argparse
import base64
import gzip
import hashlib
import html
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from http.cookiejar import LWPCookieJar
from pathlib import Path

BASE = "https://python.xidian.edu.cn"
ROOT = Path(os.environ.get("POJ_ROOT", Path.home() / "Documents/Python/python_oj"))
CACHE = Path(os.environ.get("POJ_CACHE", Path.home() / ".cache/poj"))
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
    fragment = re.sub(r"(?i)<[^>]+>", "", fragment)
    fragment = html.unescape(fragment)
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
def cached_user() -> str:
    try:
        return USER_FILE.read_text(encoding="utf-8").strip()
    except Exception:
        return os.environ.get("POJ_USER", "") or os.environ.get("OJ_USER", "").strip()


def save_user(user: str) -> None:
    if user:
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
        return html.unescape(m.group(1)).strip()
    return ""


def ensure_login(client: Client, force: bool = False) -> str:
    user = cached_user()
    if not force and user and logged_in_user(client) == user:
        return user

    user = os.environ.get("POJ_USER", "") or os.environ.get("OJ_USER", "").strip() or user
    if not user:
        user = input("学号 / 用户名: ").strip()
    password = os.environ.get("POJ_PASS", "") or os.environ.get("OJ_PASS", "")
    if not password:
        import getpass

        password = getpass.getpass("密码: ")

    client.get("/loginpage.php")
    _, raw = client.get("/csrf.php")
    csrf_m = re.search(r'name="csrf"\s+value="([^"]+)"', raw.decode("utf-8", "ignore"))
    if not csrf_m:
        raise RuntimeError("拿不到 csrf token")
    csrf = csrf_m.group(1)

    client.post(
        "/login.php",
        {
            "user_id": user,
            "password": hashlib.md5(password.encode()).hexdigest(),
            "submit": "",
            "csrf": csrf,
        },
    )
    who = logged_in_user(client)
    if not who:
        raise RuntimeError("登录失败：检查账号密码")
    save_user(who)
    print(f"✔ 已登录：{who}")
    return who


# ------------------------------------------------------------
# Problem list
# ------------------------------------------------------------
def fetch_problems(client: Client) -> list[dict]:
    problems: dict[int, dict] = {}
    for page in range(1, 30):
        _, raw = client.get(f"/problemset.php?page={page}")
        text = raw.decode("utf-8", "ignore")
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
    print("正在拉取题目列表...", file=sys.stderr)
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

    _, raw = client.get(f"/problem.php?id={pid}")
    page = raw.decode("utf-8", "ignore")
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


def show_captcha(path: Path) -> None:
    print(f"验证码图片：{path}")

    # 1. chafa：支持 kitty/sixel/iterm2/ANSI，最省心
    if shutil.which("chafa"):
        try:
            subprocess.run(
                ["chafa", "--format=symbols", "--size=72x22", str(path)],
                check=False,
            )
            return
        except Exception:
            pass

    # 2. 当前 Python 有 Pillow：直接画 ANSI 半块
    if render_captcha_ansi(path):
        return

    # 3. 当前是 venv 没 Pillow，但系统 Python 有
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

    # 4. timg / viu / kitty
    for cmd in (
        ["timg", "-g", "72x22", str(path)],
        ["viu", "-w", "72", "-h", "22", str(path)],
    ):
        if shutil.which(cmd[0]):
            try:
                subprocess.run(cmd, check=False)
                return
            except Exception:
                pass
    if os.environ.get("KITTY_WINDOW_ID") and shutil.which("kitty"):
        try:
            subprocess.run(["kitty", "+kitten", "icat", str(path)], check=False)
            return
        except Exception:
            pass

    # 5. 纯文本回退
    if shutil.which("img2txt"):
        subprocess.run(["img2txt", "-W", "72", "-H", "28", "-d", "none", "-f", "ansi", str(path)])
        return

    # 6. 图形查看器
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
        code = input("验证码（直接回车重试，Ctrl-C 取消）: ").strip()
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
            show_latest_result(client, user, pid)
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


def show_latest_result(client: Client, user: str, pid: int) -> None:
    _, raw = client.get(f"/status.php?user_id={urllib.parse.quote(user)}")
    rows = parse_status_rows(raw.decode("utf-8", "ignore"))
    row = next((r for r in rows if r["problem"] == str(pid)), None)
    if not row:
        print(f"打开状态页查看：{BASE}/status.php?user_id={user}")
        return

    sid = row["sid"]
    print(f"RunID {sid}  {row['result']}")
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
            if code != 4:
                print(f"详情：{BASE}/reinfo.php?sid={sid}")
            return
        time.sleep(1)
    print(f"\n还在评测，打开：{BASE}/status.php?user_id={user}")


# ------------------------------------------------------------
# TUI
# ------------------------------------------------------------
def tui(client: Client, refresh: bool = False) -> None:
    problems = load_problems(client, refresh=refresh)
    script = str(Path(__file__).resolve())
    py = sys.executable

    if shutil.which("fzf"):
        lines = "\n".join(
            f"{p['id']}\t{'✓' if p['accepted'] else ' '}\t{p['title']}" for p in problems
        )
        fzf_cmd = [
            "fzf",
            "--delimiter=\t",
            "--with-nth=1,2,3",
            "--reverse",
            "--prompt=poj> ",
            "--header=j/k 移动 | Ctrl-D/U 翻页 | 输入过滤 | Enter 打开 | Ctrl-S 提交 | Esc/Ctrl-Q 退出",
            "--preview",
            f"{shlex.quote(py)} {shlex.quote(script)} preview {{1}}",
            "--preview-window=right:60%:wrap",
            "--bind",
            "esc:abort,ctrl-c:abort,ctrl-q:abort,ctrl-d:half-page-down,ctrl-u:half-page-up,ctrl-f:page-down,ctrl-b:page-up",
            "--bind",
            f"ctrl-s:execute({shlex.quote(py)} {shlex.quote(script)} submit-id {{1}})",
        ]
        while True:
            proc = subprocess.run(fzf_cmd, input=lines, text=True, capture_output=True)
            if proc.returncode != 0 or not proc.stdout.strip():
                return
            pid = int(proc.stdout.split("\t", 1)[0])
            try:
                open_in_vim(client, pid)
            except Exception as e:
                print(f"打开失败：{e}", file=sys.stderr)
            # Vim 退出后重新拉取一次列表（可能刚 AC）
            lines = "\n".join(
                f"{p['id']}\t{'✓' if p['accepted'] else ' '}\t{p['title']}"
                for p in load_problems(client, refresh=True)
            )
    else:
        # 没有 fzf 时的极简回退
        for p in problems:
            print(f"{p['id']:>5}  {'✓' if p['accepted'] else ' '}  {p['title']}")
        try:
            pid = int(input("题号（回车退出）: ").strip())
        except Exception:
            return
        open_in_vim(client, pid)


# ------------------------------------------------------------
# CLI
# ------------------------------------------------------------
def main() -> int:
    parser = argparse.ArgumentParser(prog="poj", description="Xidian Python OJ TUI")
    parser.add_argument("--refresh", action="store_true", help="刷新题目列表")
    sub = parser.add_subparsers(dest="cmd")

    p_open = sub.add_parser("open", help="用 Vim 打开题目")
    p_open.add_argument("id", type=int)

    p_prev = sub.add_parser("preview", help="打印题目描述（给 fzf 用）")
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

    p_cap = sub.add_parser("_captcha", help=argparse.SUPPRESS)
    p_cap.add_argument("path")

    args = parser.parse_args()
    client = Client()
    CACHE.mkdir(parents=True, exist_ok=True)
    STATEMENT_CACHE.mkdir(parents=True, exist_ok=True)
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
        elif args.cmd == "_captcha":
            return 0 if render_captcha_ansi(Path(args.path)) else 1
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
