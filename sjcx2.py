# -*- coding: utf-8 -*-
"""
交通指路标志自动设计程序
- 分辨率: 4724 x 2835
- 蓝底白字白图形，圆角矩形，外围白色粗边线
- 中英文对照（相交道路信息1仅中文），英文固定在中下方，首字母大写其余小写
- 中文字体: 黑体(SimHei)  英文字体: Arial

【打包说明 / PyInstaller】
- 单文件模式(--onefile)运行时，内置资源被解压到临时目录 sys._MEIPASS；
  exe 同级目录则是另一条路径。二者都要能找到字体，见 resource_dir()/app_dir()。
- 若要把字体一起打进 exe，把字体放进项目 fonts/ 目录，用：
    pyinstaller -F -w --add-data "fonts;fonts" sjcx2.py   (Windows 用 ; 分隔)
    pyinstaller -F -w --add-data "fonts:fonts" sjcx2.py   (macOS/Linux 用 : 分隔)
  不打包字体也可以：程序会自动到 exe 同级目录及系统字体目录里找。
"""
import os
import sys
import traceback
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from tkinter import font as tkfont

from PIL import Image, ImageDraw, ImageFont, ImageTk  # noqa: F401

# Pillow < 9.1 只有 Image.ANTIALIAS，更高版本更名为 Image.LANCZOS
RESAMPLE = getattr(Image, "LANCZOS", None) or getattr(Image, "ANTIALIAS", 1)

# 是否处于 PyInstaller 打包后的运行环境
IS_FROZEN = getattr(sys, "frozen", False)


# -------------------- 路径解析：兼容源码运行 / PyInstaller 打包 --------------------
def app_dir():
    """exe(或脚本)所在目录。
    - 源码运行：脚本所在目录
    - 打包运行：exe 所在目录（用户放字体、保存文件的地方），**不是** _MEIPASS
    """
    try:
        if IS_FROZEN:
            return os.path.dirname(os.path.abspath(sys.executable))
        return os.path.dirname(os.path.abspath(__file__))
    except Exception:
        return os.getcwd()


def resource_dir():
    """内置资源目录（打包进 exe 的字体等）。
    - 源码运行：等同于脚本目录
    - 打包运行：PyInstaller 解压临时目录 sys._MEIPASS
    """
    if IS_FROZEN:
        meipass = getattr(sys, "_MEIPASS", None)
        if meipass:
            return meipass
    return app_dir()


# 兼容旧函数名（原代码里 _script_dir 到处用，保留别名指向"exe/脚本目录"）
def _script_dir():
    return app_dir()


# -------------------- 启动自检：避免与本地同名文件冲突 --------------------
# 常见坑：当前目录里有自己写的 Image.py / PIL.py / tkinter.py 等，
# 会遮蔽真正的库，导致 "partially initialized module 'PIL.Image' has no attribute 'core'"
# 注意：打包成 exe 后所有依赖已冻结进包，不存在 .py 遮蔽问题，故跳过该项检查。
def _check_env():
    """启动自检：同名文件冲突（仅源码模式） + Pillow 是否可用，有问题给出中文提示"""
    # 1) 同名文件冲突：只在"源码运行"时才有意义
    if not IS_FROZEN:
        conflict = ["PIL", "Image", "ImageDraw", "ImageFont", "ImageTk", "tkinter"]
        here = app_dir()
        bad = [n for n in conflict
               if os.path.exists(os.path.join(here, n + ".py"))
               or os.path.isdir(os.path.join(here, n))]
        if bad:
            return ("文件名冲突",
                    "当前目录下存在与依赖库同名的文件/文件夹：\n\n  "
                    + "\n  ".join(b + (".py" if not os.path.isdir(os.path.join(here, b)) else "/")
                                 for b in bad)
                    + "\n\n它们会遮蔽真正的 PIL / tkinter 库，导致程序无法启动。\n"
                    "请把这些文件改名或移走（尤其是 Image.py、__init__.py、PIL 文件夹），\n"
                    "然后将程序单独放到一个空文件夹中重新运行。")
    # 2) Pillow 是否可用（打包/源码都需要）
    try:
        if not hasattr(Image, "core"):
            tip = ("PIL.Image 加载不完整，通常是 Pillow 安装被中断。\n\n"
                   "请在命令行执行：\n"
                   "  python -m pip install --upgrade --force-reinstall Pillow")
            if IS_FROZEN:
                tip = ("程序内置的图像库(Pillow)加载异常，可能是打包不完整。\n"
                       "请重新打包，或联系开发者。" )
            return ("Pillow 加载不完整", tip)
    except Exception as e:
        return ("Pillow 无法导入",
                "无法导入 Pillow 图像库，错误信息：\n\n  %s\n\n"
                "请在命令行执行：\n"
                "  python -m pip install --upgrade --force-reinstall Pillow\n\n"
                "若仍报错，请确认当前文件夹中没有名为 Image.py 的文件。" % e)
    return None


def _run_selfcheck():
    """执行自检并按需弹窗。返回 True 表示通过，False 表示应退出。
    打包后即使弹窗失败也不让程序因自检本身而崩。"""
    if os.environ.get("TRAFFIC_SIGN_SELFCHECK", "1") != "1":
        return True
    err = _check_env()
    if not err:
        return True
    try:
        # 这里用 root 保底：messagebox 需要一个 Tk 实例；没有就退回打印
        try:
            _tk = tk.Tk()
            _tk.withdraw()
            tk.messagebox.showerror(err[0], err[1])
            _tk.destroy()
        except Exception:
            print(err[0] + "：" + err[1])
    except Exception:
        print(err[0] + "：" + err[1])
    return False


if not _run_selfcheck():
    sys.exit(1)

# -------------------- 常量 --------------------
W, H = 4724, 2835
BLUE = (0, 90, 200)          # 高饱和亮蓝底
WHITE = (255, 255, 255)
CORNER_R = 300              # 圆角半径
BORDER_W = 45               # 外围白色粗边线宽度（已调整为原来的一半）

# 字体查找目录：内置资源目录 + exe/脚本目录及其 fonts 子目录 + 系统字体目录。
# 打包后前两项最关键；系统目录按平台追加，非本平台路径自动跳过。
def _build_font_dirs():
    dirs = [
        resource_dir(),                       # 内置资源（打包 = _MEIPASS，源码 = 脚本目录）
        app_dir(),                            # exe/脚本同级目录（用户放字体）
        os.path.join(app_dir(), "fonts"),     # exe/脚本下 fonts 子目录
    ]
    if sys.platform.startswith("win"):
        dirs += [r"C:\Windows\Fonts"]
    elif sys.platform == "darwin":
        dirs += ["/Library/Fonts", os.path.expanduser("~/Library/Fonts")]
    else:
        dirs += ["/usr/share/fonts", os.path.expanduser("~/.fonts")]
    # 去重、去空、只留存在者，保持顺序
    seen, out = set(), []
    for d in dirs:
        if not d:
            continue
        d = os.path.abspath(d)
        if d in seen:
            continue
        seen.add(d)
        out.append(d)
    return out


FONT_DIRS = _build_font_dirs()

# 道路类型 -> 英文缩写映射（按长度降序匹配，避免"大道"被"道"抢先）
ROAD_SUFFIX = [
    ("高速公路", "Expwy"),
    ("快速路",   "Expwy"),
    ("大街",     "St"),
    ("大道",     "Blvd"),
    ("大路",     "Blvd"),
    ("公路",     "Rd"),
    ("支路",     "Rd"),
    ("巷道",     "Alley"),
    ("巷",       "Alley"),
    ("弄",       "Ln"),
    ("路",       "Rd"),
    ("街",       "St"),
    ("道",       "Ave"),
    ("桥",       "Bridge"),
    ("隧道",     "Tunnel"),
    ("广场",     "Sq"),
]


FONT_HITS = {}          # 逻辑名 -> 命中的字体文件路径（供界面显示）
_FONT_CACHE = {}        # (name_lower) -> (path, idx)，避免重复 os.walk


def _walk_find(name_lower, root, max_depth=2):
    """在 root 下查找文件名等于 name_lower 的字体，限制遍历深度。
    打包后 / 系统字体目录很大，无脑 os.walk 会很慢，这里限制层级。"""
    root = os.path.abspath(root)
    base_depth = root.rstrip(os.sep).count(os.sep)
    for cur, dirs, files in os.walk(root):
        # 控制深度：超过 max_depth 层就不再往下
        if cur.count(os.sep) - base_depth >= max_depth:
            dirs[:] = []
        low = [f.lower() for f in files]
        if name_lower in low:
            return os.path.join(cur, files[low.index(name_lower)])
    return None


def find_font(names, index=0):
    """在常见字体目录中查找字体文件。
    names: 候选文件名，或 (文件名, TTC/OTC 内子字体序号) 的元组
    结果按文件名缓存，避免启动阶段反复扫描磁盘。"""
    for item in names:
        if isinstance(item, tuple):
            name, idx = item[0], item[1]
        else:
            name, idx = item, 0
        key = name.lower()
        if key in _FONT_CACHE:
            hit = _FONT_CACHE[key]
            if hit[0]:
                return hit
            continue
        found = None
        for d in FONT_DIRS:
            if not os.path.isdir(d):
                continue
            p = _walk_find(key, d)
            if p:
                found = (p, idx)
                break
        _FONT_CACHE[key] = found or (None, 0)
        if found:
            return found
    return None, 0


def _reg(logical, names):
    """查找并登记一个逻辑字体，返回 (路径, 序号)"""
    path, idx = find_font(names)
    FONT_HITS[logical] = (path, idx)
    return path, idx


CN_FONT_PATH, CN_FONT_IDX = _reg("中文（黑体）", [
    "simhei.ttf", "wqy-microhei.ttc", "wqy-zenhei.ttc",
    "NotoSansCJK-Regular.ttc", "SourceHanSansSC-Regular.otf"])
EN_FONT_PATH, EN_FONT_IDX = _reg("英文（Arial）", [
    "arial.ttf", "LiberationSans-Regular.ttf",
    "Arimo-Regular.ttf", "DejaVuSans.ttf", "OpenSans-Regular.ttf"])
# 粗体（提示文字用）：Windows 上 simhei 本身无粗体文件，退而用微软雅黑 Bold / Noto Sans CJK Bold
CN_BOLD_PATH, CN_BOLD_IDX = _reg("中文粗体", [
    "msyhbd.ttc", "msyhbd.ttf", "simhei.ttf",
    "NotoSansCJK-Bold.ttc", "wqy-zenhei.ttc",
    "NotoSansCJK-Black.ttc", "wqy-microhei.ttc"])
EN_BOLD_PATH, EN_BOLD_IDX = _reg("英文粗体", [
    "arialbd.ttf", "LiberationSans-Bold.ttf",
    "Arimo-Bold.ttf", "DejaVuSans-Bold.ttf", "OpenSans-Bold.ttf"])

# -------------------- A 型交通标志专用字体（GB 5768.2—2022 附录 B） --------------------
# 官方字体文件名（可放在程序目录、exe 同级目录或 fonts 子目录下，任选其一即可）：
#   jtbz_A.ttf / STJTBZ.TTF / 交通标志专用字体.ttf / A型交通标志专用字体.ttf ...
# 注意：交通运输部发布的《交通标志专用字体》为商用须授权字体，本程序不内置该文件，
#       需你自行从交通运输部政府网站“公路局”栏目或正规渠道获取后放到上述目录。
GB_FONT_NAMES = [
    "jtbz_A.ttf", "jtbz_a.ttf", "STJTBZ.TTF", "stjtbz.ttf",
    "交通标志专用字体.ttf", "A型交通标志专用字体.ttf",
    "交通标志专用字体A型.ttf", "jtbz.ttf",
]
GB_FONT_PATH, GB_FONT_IDX = _reg("A型国标字体", GB_FONT_NAMES)
GB_FONT_OK = GB_FONT_PATH is not None

# 无官方字体文件时的替身：字形必须“方正等线、笔画粗壮、字高≈字宽”，
# 比默认黑体更接近 A 型观感；但仍不是国标字体，仅作视觉近似。
_GB_FALLBACK_NAMES = [
    ("AlibabaPuHuiTi-2-105-Heavy.ttf", 0),
    ("AlibabaPuHuiTi-2-115-Black.ttf", 0),
    ("AlibabaPuHuiTi-2-85-Bold.ttf", 0),
    ("OPPOSans-B.ttf", 0), ("OPPOSans-Heavy.ttf", 0),
    ("MiSans-Bold.ttf", 0), ("MiSans-Heavy.ttf", 0),
    ("NotoSansSC-Black.otf", 0), ("SourceHanSansSC-Heavy.otf", 0),
    ("msyhbd.ttc", 0), ("simhei.ttf", 0),
]
_GB_FB_PATH, _GB_FB_IDX = find_font([n for n, _ in _GB_FALLBACK_NAMES])
if _GB_FB_PATH:
    _want = dict((n.lower(), i) for n, i in _GB_FALLBACK_NAMES)
    _GB_FB_IDX = _want.get(os.path.basename(_GB_FB_PATH).lower(), 0)
FONT_HITS["国标替身字体"] = (_GB_FB_PATH, _GB_FB_IDX)

# 当前生效的字体方案："normal" = 自定义（中文黑体 / 英文 Arial）；"gb" = 一键国标 A 型
FONT_MODE = "normal"


def _ft(path, idx, size):
    if not path:
        return ImageFont.load_default()
    try:
        return ImageFont.truetype(path, size, index=idx)
    except Exception:
        try:
            return ImageFont.truetype(path, size)
        except Exception:
            return ImageFont.load_default()


def cn_font(size):
    """中文字体（随 FONT_MODE 切换）"""
    if FONT_MODE == "gb":
        if GB_FONT_OK:
            return _ft(GB_FONT_PATH, GB_FONT_IDX, size)
        return _ft(_GB_FB_PATH, _GB_FB_IDX, size)
    return _ft(CN_FONT_PATH, CN_FONT_IDX, size)


def en_font(size):
    """英文字体（随 FONT_MODE 切换；A 型字体同样含 26 个字母与 10 个数字）"""
    if FONT_MODE == "gb":
        if GB_FONT_OK:
            return _ft(GB_FONT_PATH, GB_FONT_IDX, size)
        return _ft(_GB_FB_PATH, _GB_FB_IDX, size)
    return _ft(EN_FONT_PATH, EN_FONT_IDX, size)


def cn_bold_font(size):
    return _ft(CN_BOLD_PATH, CN_BOLD_IDX, size)


def en_bold_font(size):
    return _ft(EN_BOLD_PATH, EN_BOLD_IDX, size)


def gb_font_status():
    """返回 (是否找到官方A型字体, 实际生效的字体文件路径或 None)"""
    if GB_FONT_OK:
        return True, GB_FONT_PATH
    return False, _GB_FB_PATH


def set_font_mode(mode):
    """切换字体方案：'normal' 自定义 / 'gb' 一键国标 A 型"""
    global FONT_MODE
    FONT_MODE = "gb" if mode == "gb" else "normal"
    return FONT_MODE


def current_font_name():
    ok, path = gb_font_status()
    if FONT_MODE == "gb":
        return ("A型交通标志专用字体" if ok
                else "A型近似替身（未找到官方字体文件）"), path
    return "中文黑体 / 英文 Arial", (CN_FONT_PATH or EN_FONT_PATH)


# 预览区画布背景：灰色
CANVAS_BG_HEX = "#808080"

# 提示文字在画布上的位置（原图坐标，左下角内缩）
TIP_MARGIN_X = 90
TIP_MARGIN_Y = H - 130

# 画布提示文字：红色 + 黑体加粗，字号为原来的 8 倍
TIP_COLOR = "#ff2b2b"
TIP_CN_SIZE = 368          # 46 * 8
TIP_EN_SIZE = 240          # 30 * 8
# 黑体候选：SimHei 为 Windows 黑体，其余为常见的黑体类无衬线中文字体
_TIP_FONT_CANDIDATES = ("SimHei", "黑体", "Microsoft YaHei", "微软雅黑",
                        "Noto Sans CJK SC", "WenQuanYi Micro Hei",
                        "WenQuanYi Zen Hei", "Arial")
_FAMILY_OK = {}      # 字族可用性缓存，避免每次重绘都探测

# 黑体字体“文件”候选：优先按文件加载，比按字族名更可靠
# （Tk 在字族名不存在时会静默替换成默认字体，而 Windows 上 simhei.ttf 必定存在）。
# 说明：这里不再只写死 C:\Windows\Fonts，而是把前面已找到的中文字体/粗体
# 一并纳入候选，保证打包后目标机器没有 simhei.ttf 时也一定有个可用黑体。
def _build_tip_file_candidates():
    cands = []
    if sys.platform.startswith("win"):
        cands += [r"C:\Windows\Fonts\simhei.ttf",
                  r"C:\Windows\Fonts\msyhbd.ttc",
                  r"C:\Windows\Fonts\simyou.ttc"]
    else:
        cands += ["/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
                  "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"]
    # 追加程序已定位到的字体（打包内置或同目录自带的字体优先）
    for p in (CN_FONT_PATH, CN_BOLD_PATH, _GB_FB_PATH, GB_FONT_PATH):
        if p and p not in cands:
            cands.append(p)
    return tuple(cands)


_TIP_FILE_CANDIDATES = _build_tip_file_candidates()
_TIP_FILE = None     # 命中后缓存路径
for _p in _TIP_FILE_CANDIDATES:
    try:
        if _p and os.path.exists(_p):
            _TIP_FILE = _p
            break
    except Exception:
        continue


def _family_usable(fam):
    """判断字族在本机是否真的可用。
    注意：Tk 在字族不存在时会静默替换成默认字体且不报错，
    所以必须用 family=xxx 单独建字体、比对 actual() 来确认命中。"""
    try:
        if fam in _FAMILY_OK:
            return _FAMILY_OK[fam]
        probe = tkfont.Font(family=fam, size=12)
        ok = probe.actual().get("family", "").strip().lower() == fam.strip().lower()
    except Exception:
        ok = False
    _FAMILY_OK[fam] = ok
    return ok


def tip_tkfont(size):
    """提示字体：红色 + 黑体 + 加粗，字号为原来的 8 倍。
    先在候选黑体里挑一个本机真实存在的字族，再对其叠加 weight='bold'，
    这样加粗一定作用在黑体上，不会被静默换成别的字体。"""
    size = max(1, int(size))
    # 1) 有黑体字体文件就直接按文件加载（最可靠，加粗由文件本身或 stroke 保证）
    if _TIP_FILE:
        try:
            return tkfont.Font(file=_TIP_FILE, size=size, weight="bold")
        except Exception:
            pass
    # 2) 退而按字族名找黑体，再叠加加粗
    for fam in _TIP_FONT_CANDIDATES:
        if _family_usable(fam):
            try:
                return tkfont.Font(family=fam, size=size, weight="bold")
            except Exception:
                continue
    # 兜底：系统无任何中文字体时，至少保证加粗与大字号
    return tkfont.Font(size=size, weight="bold")


def draw_canvas_tip(canvas, x, y, text):
    """在原图坐标系 (x, y) 处绘制红色黑体加粗提示（自动按缩放换算字号，最小 9pt）"""
    if not text:
        return
    zoom = getattr(canvas, "_zoom", None) or 0.25
    size = max(9, int(round(TIP_CN_SIZE * zoom / 4.0)))
    try:
        canvas.create_text(x, y, anchor="nw", fill=TIP_COLOR, text=text,
                           font=tip_tkfont(size), tags="tip")
    except Exception:
        canvas.create_text(x, y, anchor="nw", fill=TIP_COLOR, text=text, tags="tip")


# -------------------- 中文路名转英文 --------------------
try:
    from pypinyin import lazy_pinyin as _pinyin
    HAVE_PYPINYIN = True
except Exception:
    HAVE_PYPINYIN = False

PINYIN_MAP = {
    "彩": "Cai", "田": "Tian", "红": "Hong", "岭": "Ling", "深": "Shen",
    "南": "Nan", "华": "Hua", "强": "Qiang", "北": "Bei", "滨": "Bin",
    "河": "He", "笋": "Sun", "岗": "Gang", "福": "Fu", "罗": "Luo",
    "湖": "Hu", "宝": "Bao", "安": "An", "龙": "Long", "坪": "Ping",
    "光": "Guang", "明": "Ming", "盐": "Yan", "大": "Da", "鹏": "Peng",
    "环": "Huan", "春": "Chun", "风": "Feng", "东": "Dong", "门": "Men",
    "人": "Ren", "民": "Min", "建": "Jian", "设": "She", "解": "Jie",
    "放": "Fang", "中": "Zhong", "山": "Shan", "京": "Jing", "上": "Shang",
    "海": "Hai", "广": "Guang", "州": "Zhou", "圳": "Zhen", "科": "Ke",
    "技": "Ji", "创": "Chuang", "业": "Ye", "高": "Gao", "新": "Xin",
    "园": "Yuan", "工": "Gong", "商": "Shang", "心": "Xin", "文": "Wen",
    "化": "Hua", "体": "Ti", "育": "Yu", "学": "Xue", "院": "Yuan",
    "机": "Ji", "场": "Chang", "车": "Che", "站": "Zhan", "码": "Ma",
    "头": "Tou", "江": "Jiang", "林": "Lin", "花": "Hua", "城": "Cheng",
    "镇": "Zhen", "村": "Cun", "西": "Xi", "老": "Lao", "小": "Xiao",
    "前": "Qian", "后": "Hou", "左": "Zuo", "右": "You", "一": "Yi",
    "二": "Er", "三": "San", "四": "Si", "五": "Wu", "六": "Liu",
    "七": "Qi", "八": "Ba", "九": "Jiu", "十": "Shi", "道": "Dao",
    "路": "Lu", "街": "Jie", "巷": "Xiang", "弄": "Long", "桥": "Qiao",
    "隧": "Sui", "广": "Guang", "场": "Chang", "快": "Kuai",
    "速": "Su", "公": "Gong", "支": "Zhi",
}


def try_pinyin(name):
    """尽力将中文路名转拼音（无 pypinyin 时的兜底，仅覆盖常用字）"""
    return "".join(PINYIN_MAP.get(ch, ch) if '\u4e00' <= ch <= '\u9fff' else ch
                   for ch in name)


def _to_pinyin(core):
    """把路名核心（去掉道路类型后）转成连写拼音，如 彩田->Caitian 深南->Shennan"""
    if HAVE_PYPINYIN:
        joined = "".join(s for s in _pinyin(core) if s)
    else:
        joined = try_pinyin(core)
    # 首字母大写，其余小写
    return joined[:1].upper() + joined[1:].lower() if joined else joined


def to_english(name):
    """
    中文路名 -> 英文。规则：完整拼音（首字母大写其余小写）+ 道路类型缩写（首字母大写）。
    例：彩田路 -> Caitian Rd ; 彩田大道 -> Caitian Blvd
    若已是纯英文/数字则只做规范首字母大写。
    """
    name = (name or "").strip()
    if not name:
        return ""
    if all(ord(c) < 128 for c in name):
        return name[:1].upper() + name[1:].lower()

    suffix, core = "", name
    for cn, en in ROAD_SUFFIX:
        if name.endswith(cn):
            suffix, core = en, name[:-len(cn)]
            break

    py = _to_pinyin(core) or core
    return (py + " " + suffix).strip()


# -------------------- 大小与字体规格 --------------------
CN_BIG = 380        # 顶部/中部/底部中文大字（默认值）
EN_BIG = 230        # 对应英文（默认值）
CN_CROSS = 210      # 横向白块内相交道路中文

# 三组的默认 Y（文字块中心，原图坐标，基准 4724x2835）
Y_TOP = 450         # 道路信息1、2
Y_MID = 1380        # 道路信息3、4
Y_BOT = 2380        # 道路信息5、6

# 六段道路信息的默认布局：cx/cy 为文字块中心
DEFAULT_LAYOUT = {
    "r1": {"cx": int(W * 0.26), "cy": Y_TOP, "cn": CN_BIG, "en": EN_BIG},
    "r2": {"cx": int(W * 0.74), "cy": Y_TOP, "cn": CN_BIG, "en": EN_BIG},
    "r3": {"cx": 930,  "cy": Y_MID, "cn": CN_BIG, "en": EN_BIG},
    "r4": {"cx": 3700, "cy": Y_MID, "cn": CN_BIG, "en": EN_BIG},
    "r5": {"cx": int(W * 0.26), "cy": Y_BOT, "cn": CN_BIG, "en": EN_BIG},
    "r6": {"cx": int(W * 0.74), "cy": Y_BOT, "cn": CN_BIG, "en": EN_BIG},
}
LABELS6 = {
    "r1": "道路信息1（顶部左）", "r2": "道路信息2（顶部右）",
    "r3": "道路信息3（中部左）", "r4": "道路信息4（中部右）",
    "r5": "道路信息5（底部左）", "r6": "道路信息6（底部右）",
}
KEYS6 = ["r1", "r2", "r3", "r4", "r5", "r6"]
CN_MIN, CN_MAX = 60, 900
EN_MIN, EN_MAX = 40, 600


def text_block(draw, cx, cy, cn, en, cn_size=CN_BIG, en_size=EN_BIG,
               cn_color=WHITE, en_color=WHITE):
    """在 (cx,cy) 为中心绘制：中文在上、英文紧贴其下的文本块，返回总高度"""
    fcn, fen = cn_font(cn_size), en_font(en_size)
    cn, en = cn or "", en or ""

    bb_cn = draw.textbbox((0, 0), cn, font=fcn) if cn else (0, 0, 0, 0)
    cn_w, cn_h = bb_cn[2] - bb_cn[0], bb_cn[3] - bb_cn[1]
    bb_en = draw.textbbox((0, 0), en, font=fen) if en else (0, 0, 0, 0)
    en_w, en_h = bb_en[2] - bb_en[0], bb_en[3] - bb_en[1]

    gap = max(8, int(cn_size * 0.07)) if en else 0
    total_h = cn_h + (gap + en_h if en else 0)
    top = cy - total_h / 2.0

    if cn:
        draw.text((cx - cn_w / 2.0 - bb_cn[0], top - bb_cn[1]), cn,
                  font=fcn, fill=cn_color)
    if en:
        draw.text((cx - en_w / 2.0 - bb_en[0], top + cn_h + gap - bb_en[1]), en,
                  font=fen, fill=en_color)
    return total_h


# -------------------- 绘制标志 --------------------
def draw_sign(data, layout=None):
    """layout: {key: {"cx","cy","cn","en"}}，缺省用 DEFAULT_LAYOUT"""
    img = Image.new("RGB", (W, H), BLUE)
    d = ImageDraw.Draw(img)

    # 外围白色粗边线（圆角矩形描边）
    m = BORDER_W // 2 + 20
    d.rounded_rectangle([m, m, W - m, H - m], radius=CORNER_R,
                        outline=WHITE, width=BORDER_W)

    cx, cy = W // 2, H // 2

    # ---------- 中央十字交叉图形（绝对居中） ----------
    # 竖杆与横条宽度相等；竖杆上端收为三角箭头，下端平截；横条两端各收为三角箭头
    SHAFT_W = 240                    # 竖杆宽 = 横条高 = 箭头底边宽（原 360 的 2/3）
    HEAD = 280                       # 箭头三角的高（尖端到底边），随宽度同步缩为 2/3
    SPAN_W = int(W * 0.50)           # 图形横向总跨度 ≈ 牌宽 1/2（含两端箭头）
    SPAN_H = int(H * 0.58)           # 图形纵向总高（箭头尖→平截端）≈ 牌高 58%
    half = SHAFT_W // 2

    v_top = cy - SPAN_H // 2                 # 竖箭头尖端
    v_bottom = cy + SPAN_H // 2              # 竖杆平截端（无箭头）
    # 横白条 + 左右箭头整体下移两个"身位"（2 倍白条宽），相交道路信息1 同步跟随
    cy_h = cy + SHAFT_W * 2
    h_left = cx - SPAN_W // 2                # 左箭头尖端
    h_right = cx + SPAN_W // 2               # 右箭头尖端
    bar_top, bar_bottom = cy_h - half, cy_h + half

    # 竖杆矩形（宽 SHAFT_W），上端留出三角箭头的高度
    d.rectangle([cx - half, v_top + HEAD, cx + half, v_bottom], fill=WHITE)
    # 上端箭头：底边与竖杆等宽且紧贴竖杆顶端
    d.polygon([(cx, v_top),
               (cx - half, v_top + HEAD),
               (cx + half, v_top + HEAD)], fill=WHITE)

    # 横条矩形（高 SHAFT_W，与竖杆等宽），两端留出三角箭头
    d.rectangle([h_left + HEAD, bar_top, h_right - HEAD, bar_bottom], fill=WHITE)
    # 左端箭头：尖端即横条最左端，底边与横条等高且紧贴横条
    d.polygon([(h_left, cy_h),
               (h_left + HEAD, bar_top),
               (h_left + HEAD, bar_bottom)], fill=WHITE)
    # 右端箭头：尖端即横条最右端，底边与横条等高且紧贴横条
    d.polygon([(h_right, cy_h),
               (h_right - HEAD, bar_top),
               (h_right - HEAD, bar_bottom)], fill=WHITE)

    # ---------- 中心节点：直接在横白条上反蓝写相交道路信息1（无六边形框） ----------
    inter = (data.get("intersect") or "").strip()
    if inter:
        fcn = cn_font(CN_CROSS)
        bb = d.textbbox((0, 0), inter, font=fcn)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        size = CN_CROSS          # 实际生效字号（可能因超出横条而自动下调）
        # 若文字比横条高，则按比例缩小到横条内
        if th > SHAFT_W * 0.88:
            size = max(40, int(CN_CROSS * (SHAFT_W * 0.88) / th))
            fcn = cn_font(size)
            bb = d.textbbox((0, 0), inter, font=fcn)
            tw, th = bb[2] - bb[0], bb[3] - bb[1]
        # 若文字比横条中段（不含两端箭头）宽，也按比例缩小
        mid_w = (h_right - HEAD) - (h_left + HEAD)
        if tw > mid_w * 0.94:
            size = max(40, int(size * (mid_w * 0.94) / tw))
            fcn = cn_font(size)
            bb = d.textbbox((0, 0), inter, font=fcn)
            tw, th = bb[2] - bb[0], bb[3] - bb[1]
        d.text((cx - tw / 2.0 - bb[0], cy_h - th / 2.0 - bb[1]), inter,
               font=fcn, fill=BLUE)   # 与横白条同步下移

    # ---------- 六段道路信息（位置/字号由 layout 决定） ----------
    lo = layout or DEFAULT_LAYOUT
    for key in KEYS6:
        cfg = lo.get(key) or DEFAULT_LAYOUT[key]
        en = to_english(data.get(key, ""))
        text_block(d, cfg["cx"], cfg["cy"], data.get(key, ""), en,
                   cn_size=cfg["cn"], en_size=cfg["en"])

    return img


# -------------------- GUI --------------------
class App:
    def __init__(self, root):
        self.root = root
        self.root.title("深圳市交通指路标志自动设计软件 by sz_tboy")
        self.root.geometry("1240x820")
        self.preview_img = None
        self._photo = None            # 必须持有引用，否则 TK 会回收图片导致空白
        self._after_id = None
        self._zoom = None             # None = 适应窗口
        self._rendering = False
        # 每段道路信息的中文字号 / 英文字号 / 中心位置，可被"调整"对话框修改
        self.tune = {k: {"cx": v["cx"], "cy": v["cy"], "cn": v["cn"], "en": v["en"]}
                     for k, v in DEFAULT_LAYOUT.items()}
        self.tune_win = None          # 字号/位置调整窗口（单例）
        self._drag = None             # 预览区拖动状态
        self._sel_key = None          # 当前选中的道路信息（拖动或键盘微调的对象）
        self._status = ""             # 预览左上角提示文字
        self._gb_mode = False         # 是否已切换到 A 型交通标志专用字体
        self._id_after = None

        self.fields = [
            ("r1", "道路信息1（顶部左）", "彩田路"),
            ("r2", "道路信息2（顶部右）", "红岭路"),
            ("r3", "道路信息3（中部左）", "深南大道"),
            ("r4", "道路信息4（中部右）", "华强北路"),
            ("r5", "道路信息5（底部左）", "滨河大道"),
            ("r6", "道路信息6（底部右）", "笋岗路"),
            ("intersect", "相交道路信息1（仅中文）", "福田路"),
        ]
        self.vars = {}
        self._build()

        missing = []
        if not CN_FONT_PATH:
            missing.append("黑体(中文字体)")
        if not EN_FONT_PATH:
            missing.append("Arial(英文字体)")
        if missing:
            self.root.after(300, lambda: messagebox.showwarning(
                "字体提示",
                "未找到以下字体，已使用替代字体渲染：\n" + "、".join(missing) +
                "\n\n（可把 simhei.ttf / arial.ttf 放到程序目录或 fonts 子目录下；\n"
                "  在装有黑体/Arial 的 Windows 系统上会正常显示）"))

        self._sync_gb_label()
        if GB_FONT_OK:
            self.root.after(400, lambda: self._set_status(
                "已加载 A型交通标志专用字体（%s）：当前国标模式，中英文均为 A 型"
                % os.path.basename(GB_FONT_PATH)))
        if not GB_FONT_OK:
            self.root.after(500, lambda: self._set_status(
                "未找到 A型交通标志专用字体文件（jtbz_A.ttf 等），一键国标将用粗壮等线"
                "字体近似替代；把字体文件放到程序目录即可完全合规"))

        # 窗口尺寸稳定后再渲染，避免拿到 1px 的初始尺寸
        self.root.update_idletasks()
        self.root.after(120, self.refresh)
        self.canvas_lb.bind("<Configure>", self._on_canvas_resize)

    # ---------- 界面 ----------
    def _build(self):
        paned = ttk.PanedWindow(self.root, orient="horizontal")
        paned.pack(fill="both", expand=True)

        left = ttk.LabelFrame(paned, text="道路信息输入", padding=10)
        paned.add(left, weight=0)

        self.entries = {}
        for key, label, default in self.fields:
            self.vars[key] = tk.StringVar(value=default)
            row = ttk.Frame(left)
            row.pack(fill="x", pady=4)
            ttk.Label(row, text=label, width=22).pack(side="left")
            ent = ttk.Entry(row, textvariable=self.vars[key], width=20)
            ent.pack(side="left", fill="x", expand=True)
            ent.bind("<KeyRelease>", self._schedule_refresh)
            ent.bind("<FocusOut>", lambda e: self.refresh(), add="+")
            self.entries[key] = ent

        self.en_preview = tk.Text(left, height=7, width=40, foreground="#444",
                                  wrap="none", font=("TkDefaultFont", 9))
        self.en_preview.pack(pady=6, fill="x")
        self._update_en_preview()

        # 按钮区：每行最多 5 个，第 6 个起自动换到下一行
        btns = ttk.Frame(left)
        btns.pack(fill="x", pady=6)
        BTNS_PER_ROW = 5
        specs = [
            ("刷新预览", self.refresh, False),
            ("保存图片…", self.save, False),
            ("放大", lambda: self._zoom_by(1.25), False),
            ("缩小", lambda: self._zoom_by(0.8), False),
            ("适应窗口", self._zoom_fit, False),
            ("调整字体大小…", self.open_tune_font, False),
            ("调整文字位置…", self.open_tune_pos, False),
            ("Y联动调整…", self.open_tune_link, False),
            ("一键国标", self.toggle_gb, True),
        ]
        # 只建实际用到的行（9 个按钮 → 2 行），不留空行占位
        n_rows = (len(specs) + BTNS_PER_ROW - 1) // BTNS_PER_ROW
        rows = []
        for _ in range(n_rows):
            r = ttk.Frame(btns)
            r.pack(fill="x", pady=2)
            rows.append(r)

        def _row(i):
            return rows[i // BTNS_PER_ROW]

        for i, (label, cmd, keep) in enumerate(specs):
            b = ttk.Button(_row(i), text=label, command=cmd)
            b.pack(side="left", padx=2, pady=1)
            if keep:
                self.gb_btn = b

        # 国标状态标签放在最后一行按钮右侧，不占用按钮位
        self.gb_lb = ttk.Label(_row(len(specs)), text="", foreground="#0a6")
        self.gb_lb.pack(side="left", padx=(6, 2))

        tip = ("提示：\n"
               "1.国家统一的指路标志字体为A型交通标志专用字体：\n"
               "《道路交通标志和标线 第2部分：道路交通标志》（GB 5768.2-2022）\n"
               "2.深圳市标准为《城市道路交通管理设施设置技术规程》（SJG 166-2024），为专有字体\n"
               "3.本程序中文用黑体，英文用Arial字体替代\n"
               "4.仅供学习交流，禁止用于商业用途")
        ttk.Label(left, text=tip, foreground="red", font=("黑体", 22, "bold"), justify="left",
                  wraplength=800).pack(anchor="w", pady=(4, 0))

        right = ttk.LabelFrame(paned, text="设计预览（滚轮可缩放）", padding=6)
        paned.add(right, weight=1)

        # Canvas + scrollregion 方案：内部坐标固定为 0~W / 0~H，缩放只改显示尺寸
        self.canvas = tk.Canvas(right, background=CANVAS_BG_HEX,
                                highlightthickness=0, width=760, height=460)
        vsb = ttk.Scrollbar(right, orient="vertical", command=self.canvas.yview)
        hsb = ttk.Scrollbar(right, orient="horizontal", command=self.canvas.xview)
        self.canvas.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        vsb.pack(side="right", fill="y")
        hsb.pack(side="bottom", fill="x")
        self.canvas.pack(side="left", fill="both", expand=True)
        self.canvas_lb = self.canvas        # 兼容绑定用

        self.canvas.bind("<MouseWheel>", self._on_wheel)        # Windows
        self.canvas.bind("<Button-4>", self._on_wheel)          # Linux 上滚
        self.canvas.bind("<Button-5>", self._on_wheel)          # Linux 下滚
        self.canvas.bind("<ButtonPress-1>", self._on_press)
        self.canvas.bind("<B1-Motion>", self._on_drag)
        self.canvas.bind("<ButtonRelease-1>", self._on_release)
        self.canvas.focus_set()
        for seq in ("<Up>", "<Down>", "<Left>", "<Right>",
                    "<Shift-Up>", "<Shift-Down>", "<Shift-Left>", "<Shift-Right>",
                    "<Escape>"):
            self.canvas.bind(seq, self._on_key)

    # ---------- 事件 ----------
    def _schedule_refresh(self, event=None):
        self._update_en_preview()
        if self._after_id:
            self.root.after_cancel(self._after_id)
        self._after_id = self.root.after(350, self.refresh)

    def _on_canvas_resize(self, event=None):
        if self._zoom is None:
            self._render_preview("nw")

    def _on_wheel(self, event):
        if event.delta > 0 or getattr(event, "num", 0) == 4:
            self._zoom_by(1.15)
        else:
            self._zoom_by(1 / 1.15)

    def _zoom_by(self, factor, anchor=None):
        """factor>1 放大。缩放一律以左上角为锚点，不产生灰色留白"""
        cw = max(self.canvas.winfo_width(), 1)
        ch = max(self.canvas.winfo_height(), 1)
        cur = self._zoom if self._zoom else min(cw / W, ch / H)
        self._zoom = max(0.03, min(1.0, cur * factor))
        self._render_preview("nw")

    def _zoom_fit(self):
        self._zoom = None
        self._render_preview("nw")

    # ---------- 数据 ----------
    def _update_en_preview(self):
        lines = []
        for key, label, _ in self.fields:
            if key == "intersect":
                lines.append("[相交] %s   (仅中文)" % self.vars[key].get())
            else:
                lines.append("%s\n     -> %s" % (label, to_english(self.vars[key].get())))
        self.en_preview.config(state="normal")
        self.en_preview.delete("1.0", "end")
        self.en_preview.insert("end", "\n".join(lines))
        self.en_preview.config(state="disabled")

    def _collect(self):
        return {k: self.vars[k].get() for k, _, _ in self.fields}

    def _commit_tune(self):
        """调整对话框改动后：防抖重绘"""
        if self._id_after:
            self.root.after_cancel(self._id_after)
        self._id_after = self.root.after(120, self.refresh)

    # ---------- 字体大小 / 文字位置调整 ----------
    def _close_tune(self):
        if self.tune_win is not None:
            try:
                self.tune_win.destroy()
            except Exception:
                pass
            self.tune_win = None

    def open_tune_font(self):
        self._open_tune("font")

    def open_tune_pos(self):
        self._open_tune("pos")

    def open_tune_link(self):
        self._open_tune("link")

    # ---------- Y 坐标联动（1-2 / 3-4 / 5-6 成组同步） ----------
    def _partner_of(self, key):
        """返回与 key 同组联动的另一段 key（未启用联动窗口时也返回，保证行为一致）"""
        for a, b, _name in self._link_groups():
            if a == key:
                return b
            if b == key:
                return a
        return None

    def _link_groups(self):
        return [("r1", "r2", "道路信息1 & 2（顶部）"),
                ("r3", "r4", "道路信息3 & 4（中部）"),
                ("r5", "r6", "道路信息5 & 6（底部）")]

    def _set_link_y(self, a, b, val):
        """把一组左右两段的中心 Y 同时设为 val（夹紧到画布范围内）"""
        try:
            v = int(round(float(val)))
        except (TypeError, ValueError):
            return
        v = max(-H, min(2 * H, v))
        if self.tune[a]["cy"] == v and self.tune[b]["cy"] == v:
            return
        self.tune[a]["cy"] = v
        self.tune[b]["cy"] = v
        self._commit_tune()
        self._sync_link_vars()

    def _nudge_link_y(self, a, b, delta):
        self._set_link_y(a, b, self.tune[a]["cy"] + delta)

    def _sync_link_vars(self):
        """重绘/拖动后把最新的 Y 回写到联动对话框的输入框"""
        vs = getattr(self, "_link_vars", None)
        if not vs:
            return
        for (a, b), var in vs.items():
            try:
                if int(var.get()) != self.tune[a]["cy"]:
                    var.set(self.tune[a]["cy"])
            except Exception:
                pass

    def _build_link_dialog(self, win):
        ttk.Label(win, text="同一组的两段文字始终使用同一个中心 Y，改其中一个另一个同步跟随；\n"
                            "X 坐标与字号不受影响，可单独在“调整文字位置…”中修改。",
                  justify="left", foreground="#555", wraplength=520
                  ).grid(row=0, column=0, columnspan=6, padx=12, pady=(10, 4), sticky="w")
        ttk.Label(win, text="分组", width=22).grid(row=1, column=0, padx=(12, 4))
        ttk.Label(win, text="联动中心 Y", width=12).grid(row=1, column=1, padx=4)
        ttk.Label(win, text="微调", width=16).grid(row=1, column=2, padx=4)
        ttk.Label(win, text="当前 X（左 / 右）", width=20).grid(row=1, column=3, padx=4, sticky="w")

        self._link_vars = {}
        for r, (a, b, name) in enumerate(self._link_groups(), start=2):
            ttk.Label(win, text=name, width=22, anchor="w"
                      ).grid(row=r, column=0, padx=(12, 4), pady=4)
            var = tk.IntVar(value=self.tune[a]["cy"])
            var.trace_add("write", lambda *args, aa=a, bb=b, v=var:
                          self._set_link_y(aa, bb, v.get()))
            sp = ttk.Spinbox(win, from_=-H, to=2 * H, textvariable=var, width=10)
            sp.grid(row=r, column=1, padx=4)
            sp.bind("<MouseWheel>", lambda e: "break")

            box = ttk.Frame(win)
            box.grid(row=r, column=2, padx=4)
            for txt, d in (("−10", -10), ("−1", -1), ("+1", 1), ("+10", 10)):
                ttk.Button(box, text=txt, width=4,
                           command=lambda aa=a, bb=b, dd=d:
                           self._nudge_link_y(aa, bb, dd)
                           ).pack(side="left", padx=1)

            xvar = tk.StringVar(value="%d / %d" % (self.tune[a]["cx"], self.tune[b]["cx"]))
            ent = ttk.Entry(win, textvariable=xvar, width=16)
            ent.grid(row=r, column=3, padx=4, sticky="w")
            ent.config(state="readonly")
            ttk.Button(win, text="对齐 Y 到…", width=11,
                       command=lambda aa=a, bb=b, vv=var: self._ask_link_y(aa, bb, vv)
                       ).grid(row=r, column=4, padx=4)

        bar = ttk.Frame(win)
        bar.grid(row=6, column=0, columnspan=6, pady=(10, 12), padx=12, sticky="w")
        ttk.Button(bar, text="恢复默认", command=self._reset_tune).pack(side="left", padx=3)
        ttk.Button(bar, text="打开文字位置调整",
                   command=lambda: (self._close_tune(), self.open_tune_pos())
                   ).pack(side="left", padx=3)
        ttk.Button(bar, text="关闭", command=self._close_tune).pack(side="left", padx=12)

    def _ask_link_y(self, a, b, var):
        """手工输入一个精确 Y（避免拖动/微调不够精确）"""
        win = tk.Toplevel(self.root)
        win.title("设置联动 Y")
        win.transient(self.root)
        win.resizable(False, False)
        ttk.Label(win, text="%s 的新中心 Y（原图坐标）：" % LABELS6[a]
                  ).grid(row=0, column=0, padx=12, pady=(12, 6))
        v = tk.IntVar(value=self.tune[a]["cy"])
        sp = ttk.Spinbox(win, from_=-H, to=2 * H, textvariable=v, width=12)
        sp.grid(row=0, column=1, padx=(0, 12))
        sp.focus_set()

        def ok():
            self._set_link_y(a, b, v.get())
            win.destroy()

        bar = ttk.Frame(win)
        bar.grid(row=1, column=0, columnspan=2, pady=(4, 12))
        ttk.Button(bar, text="确定", width=8, command=ok).pack(side="left", padx=4)
        ttk.Button(bar, text="取消", width=8, command=win.destroy).pack(side="left", padx=4)
        win.bind("<Return>", lambda e: ok())
        win.bind("<Escape>", lambda e: win.destroy())

    def _open_tune(self, mode):
        """mode='font' 调字号；mode='pos' 调位置（含字号快捷入口）"""
        if self.tune_win is not None:
            try:
                if self.tune_win.winfo_exists():
                    self.tune_win.lift()
                    self.tune_win.focus_force()
                    return
            except Exception:
                self.tune_win = None

        win = tk.Toplevel(self.root)
        self.tune_win = win
        win.title({"font": "调整字体大小", "pos": "调整文字位置",
                   "link": "Y坐标联动调整"}[mode])
        win.transient(self.root)
        win.resizable(False, False)
        win.protocol("WM_DELETE_WINDOW", self._close_tune)

        head = {"font": "分别设置 6 段道路信息的中文字号与英文字号（单位：原图像素）",
                "pos": "分别设置 6 段道路信息的中心坐标，也可在右侧预览中直接拖动文字（无需点选）",
                "link": "按组联动：同一组的左右两段共用同一个中心 Y"}[mode]
        if mode == "link":
            self._link_vars = {}
            self._build_link_dialog(win)
            self._tune_mode = mode
            return
        ttk.Label(win, text=head, justify="left", wraplength=560
                  ).grid(row=0, column=0, columnspan=8, padx=12, pady=(10, 6), sticky="w")

        # 表头
        hdr = ("道路信息", "中文字号", "英文字号") if mode == "font"             else ("道路信息", "中心 X", "中心 Y", "中文字号")
        ttk.Label(win, text=hdr[0], width=20).grid(row=1, column=0, padx=(12, 4))
        for i, h in enumerate(hdr[1:], start=1):
            ttk.Label(win, text=h, width=11).grid(row=1, column=i, padx=4)
        if mode == "pos":
            ttk.Label(win, text="(原图坐标 X:0~%d  Y:0~%d)" % (W, H), foreground="#777"
                      ).grid(row=1, column=4, columnspan=2, padx=6, sticky="w")

        self._tune_vars = {}
        for r, key in enumerate(KEYS6, start=2):
            cfg = self.tune[key]
            ttk.Label(win, text=LABELS6[key], width=20, anchor="w"
                      ).grid(row=r, column=0, padx=(12, 4), pady=3)
            if mode == "font":
                items = [("cn", cfg["cn"], CN_MIN, CN_MAX), ("en", cfg["en"], EN_MIN, EN_MAX)]
                cols = [1, 2]
            else:
                items = [("cx", cfg["cx"], -W, 2 * W), ("cy", cfg["cy"], -H, 2 * H),
                         ("cn", cfg["cn"], CN_MIN, CN_MAX)]
                cols = [1, 2, 3]
            for (attr, val, lo, hi), col in zip(items, cols):
                var = tk.IntVar(value=int(val))
                var.trace_add("write", lambda *a, k=key, at=attr, v=var, lo=lo, hi=hi:
                              self._on_tune_change(k, at, v, lo, hi))
                sp = ttk.Spinbox(win, from_=lo, to=hi, textvariable=var, width=10)
                sp.grid(row=r, column=col, padx=4, pady=3)
                sp.bind("<MouseWheel>", lambda e: "break")   # 防止滚轮误改
                self._tune_vars[(key, attr)] = var

        if mode == "pos":
            ttk.Label(win, text="提示：也可直接在右侧预览里按住某段路名拖动来移动，"
                                "方向键微调 1px（Shift 为 10px）",
                      foreground="#777", justify="left", wraplength=540
                      ).grid(row=len(KEYS6) + 2, column=0, columnspan=4,
                             padx=12, pady=(6, 0), sticky="w")

        bar = ttk.Frame(win)
        bar.grid(row=len(KEYS6) + 3, column=0, columnspan=8, pady=(10, 12), padx=12, sticky="w")
        ttk.Button(bar, text="恢复默认", command=self._reset_tune).pack(side="left", padx=3)
        ttk.Button(bar, text="打开字体大小调整",
                   command=lambda: (self._close_tune(), self.open_tune_font())
                   ).pack(side="left", padx=3)
        ttk.Button(bar, text="关闭", command=self._close_tune).pack(side="left", padx=12)
        self._tune_mode = mode
        self._refresh_tune_pos_label()

    def _on_tune_change(self, key, attr, var, lo, hi):
        try:
            v = int(var.get())
        except Exception:
            return
        v = max(lo, min(hi, v))
        if self.tune[key][attr] == v:
            return
        self.tune[key][attr] = v
        self._commit_tune()
        if attr in ("cx", "cy"):
            self._refresh_tune_pos_label()

    def _reset_tune(self):
        for k in KEYS6:
            d = DEFAULT_LAYOUT[k]
            self.tune[k] = {"cx": d["cx"], "cy": d["cy"], "cn": d["cn"], "en": d["en"]}
        for (key, attr), var in getattr(self, "_tune_vars", {}).items():
            var.set(self.tune[key][attr])
        self.refresh()
        if getattr(self, "_tune_mode", None) == "pos":
            self._refresh_tune_pos_label()
        self._sync_link_vars()

    # ---------- 预览中直接拖动 ----------
    # ---------- 一键国标（A 型交通标志专用字体） ----------
    def toggle_gb(self):
        """在「自定义字体」与「A 型国标字体」之间切换；6 段中英文一起换"""
        self._gb_mode = not self._gb_mode
        set_font_mode("gb" if self._gb_mode else "normal")
        self._sync_gb_label()
        self.refresh()

    def _sync_gb_label(self):
        name, path = current_font_name()
        ok, _ = gb_font_status()
        if self._gb_mode:
            self.gb_btn.config(text="恢复自定义字体")
            self.gb_lb.config(text=("当前：A型国标字体" if ok
                                    else "当前：A型近似（未找到官方字体）"),
                              foreground="#0a6" if ok else "#c60")
        else:
            self.gb_btn.config(text="一键国标")
            self.gb_lb.config(text="当前：黑体 / Arial", foreground="#555")

    def _set_status(self, text):
        """记录提示文字并立刻用红色黑体加粗画到预览左上角"""
        self._status = text
        self._paint_tip()

    def _paint_tip(self):
        try:
            self.canvas.delete("tip")
        except Exception:
            pass
        draw_canvas_tip(self.canvas, TIP_MARGIN_X, TIP_MARGIN_Y,
                        getattr(self, "_status", "") or "")

    def _refresh_tune_pos_label(self):
        """拖动/微调过程中同步刷新左上角的红色坐标提示"""
        k = getattr(self, "_sel_key", None)
        if k:
            self._set_status("正在调整：%s  →  X=%d  Y=%d   （拖动画布文字可移动，"
                             "方向键微调 1px，Shift+方向键 10px）"
                             % (LABELS6[k], self.tune[k]["cx"], self.tune[k]["cy"]))

    def _hit_test(self, x, y):
        """命中检测：以各段文字包围盒判断点中了哪一段（x,y 为画布逻辑坐标）"""
        hit, best = None, None
        for key in KEYS6:
            cfg = self.tune[key]
            cn = self.vars[key].get() or ""
            en = to_english(cn)
            fcn, fen = cn_font(cfg["cn"]), en_font(cfg["en"])
            bb_cn = fcn.getbbox(cn) if cn else (0, 0, 0, 0)
            bb_en = fen.getbbox(en) if en else (0, 0, 0, 0)
            pad = 90
            left = cfg["cx"] - max(bb_cn[2] - bb_cn[0], bb_en[2] - bb_en[0]) / 2.0 - pad
            right = cfg["cx"] + max(bb_cn[2] - bb_cn[0], bb_en[2] - bb_en[0]) / 2.0 + pad
            top = cfg["cy"] - pad
            bottom = cfg["cy"] + (bb_cn[3] - bb_cn[1]) + max(8, int(cfg["cn"] * 0.07)) +                 (bb_en[3] - bb_en[1]) + pad
            if left <= x <= right and top <= y <= bottom:
                area = (right - left) * (bottom - top)
                if best is None or area < best:
                    hit, best = key, area
        return hit

    def _on_press(self, event):
        if self.preview_img is None:
            return
        self.canvas.focus_set()
        x = self.canvas.canvasx(event.x)
        y = self.canvas.canvasy(event.y)
        key = self._hit_test(x, y)
        if key is None:
            return
        if self.tune_win is None:
            self.open_tune_pos()
        self._sel_key = key
        self._drag = {"key": key, "link": self._partner_of(key),
                      "last": (x, y), "ox": self.tune[key]["cx"], "oy": self.tune[key]["cy"]}
        self.canvas.config(cursor="fleur")
        self._refresh_tune_pos_label()

    def _on_drag(self, event):
        if not self._drag:
            return
        x = self.canvas.canvasx(event.x)
        y = self.canvas.canvasy(event.y)
        lx, ly = self._drag["last"]
        key = self._drag["key"]
        self.tune[key]["cx"] = int(round(self.tune[key]["cx"] + (x - lx)))
        self.tune[key]["cy"] = int(round(self.tune[key]["cy"] + (y - ly)))
        # 联动：同组另一段跟随同一 Y（X 保持各自独立）
        partner = self._drag.get("link")
        if partner:
            self.tune[partner]["cy"] = self.tune[key]["cy"]
            self._sync_tune_vars(partner, "cy")
        self._drag["last"] = (x, y)
        self._sync_tune_vars(key, "cx")
        self._sync_tune_vars(key, "cy")
        self._commit_tune()
        self._refresh_tune_pos_label()
        self._sync_link_vars()

    def _on_release(self, event):
        d = self._drag
        self._drag = None
        self.canvas.config(cursor="")
        if d:
            k = d["key"]
            self._set_status("已移动：%s  →  X=%d  Y=%d%s" %
                             (LABELS6[k], self.tune[k]["cx"], self.tune[k]["cy"],
                              "（同组已联动）" if d.get("link") else ""))

    def _on_key(self, event):
        if self._drag:
            return
        sym = event.keysym
        if sym == "Escape":
            # 取消选中，并清除左上角提示
            self._sel_key = None
            self._set_status("")
            return "break"
        moving = {"Up": (0, -1), "Down": (0, 1), "Left": (-1, 0), "Right": (1, 0)}
        if sym not in moving:
            return
        dx, dy = moving[sym]
        step = 10 if (event.state & 0x1) else 1      # Shift = 10px
        # 先选中某一段（在预览里点一下）再用方向键微调；未选中时默认调道路信息1
        key = self._sel_key or "r1"
        self._sel_key = key
        self.tune[key]["cx"] += dx * step
        self.tune[key]["cy"] += dy * step
        partner = self._partner_of(key)
        if partner:
            self.tune[partner]["cy"] = self.tune[key]["cy"]
            self._sync_tune_vars(partner, "cy")
        self._sync_tune_vars(key, "cx")
        self._sync_tune_vars(key, "cy")
        self._commit_tune()
        self._sync_link_vars()
        self._refresh_tune_pos_label()
        return "break"

    def _sync_tune_vars(self, key, attr):
        var = getattr(self, "_tune_vars", {}).get((key, attr))
        if var is not None:
            try:
                var.set(int(self.tune[key][attr]))
            except Exception:
                pass

    # ---------- 渲染 ----------
    def refresh(self):
        self._after_id = None
        self._update_en_preview()
        try:
            self.preview_img = draw_sign(self._collect(), self.tune)
        except Exception as e:
            import traceback
            traceback.print_exc()
            messagebox.showerror("生成失败", "绘制标志时出错：\n\n%s" % e)
            return
        self._render_preview()

    def _render_preview(self, anchor="keep"):
        """把 preview_img 画到 Canvas 上。
        anchor='nw'：缩放/重绘时以左上角为焦点，画布不出现大片灰色留白；
        anchor='keep'：保留当前滚动位置（仅内容重绘时用）。
        任何一步失败都会在界面上留提示，不静默。"""
        if self._rendering:
            return
        self._rendering = True
        try:
            if self.preview_img is None:
                return
            cw = self.canvas.winfo_width()
            ch = self.canvas.winfo_height()
            if cw < 20 or ch < 20:
                self.root.after(150, lambda: self._render_preview(anchor))
                return

            # 画布底色：灰色
            self.canvas.config(background=CANVAS_BG_HEX)

            old_zoom = self._zoom or 0.0
            keep = (anchor == "keep" and old_zoom > 0.0)
            zoom = self._zoom if self._zoom else min(cw / W, ch / H)
            zoom = max(0.03, min(1.0, zoom))
            tw, th = max(1, int(W * zoom)), max(1, int(H * zoom))
            # 预览位图不超过 2400px，避免放大时占满内存、拖慢界面
            if tw > 2400 or th > 2400:
                k = 2400.0 / max(tw, th)
                tw, th = max(1, int(tw * k)), max(1, int(th * k))

            thumb = self.preview_img.resize((tw, th), RESAMPLE)
            if thumb.mode not in ("RGB", "RGBA"):
                thumb = thumb.convert("RGB")
            self._photo = ImageTk.PhotoImage(thumb)   # 持有引用，防止被 GC 回收成空白

            # 缩放前先记下左上角锚点（逻辑坐标）。anchor='nw' 时强制回到左上角
            if not keep:
                fx0 = fy0 = 0.0
            else:
                vx, vy = self.canvas.xview(), self.canvas.yview()
                fx0 = vx[0] + (vx[1] - vx[0]) * 2.0 / max(cw, 1)   # 左上角往里 2px，避免浮点误差
                fy0 = vy[0] + (vy[1] - vy[0]) * 2.0 / max(ch, 1)

            new_zoom = tw / float(W)
            self._zoom = new_zoom
            # 画布逻辑坐标固定为 0~W × 0~H，缩放只改变位图尺寸，滚动条随之自适应
            self.canvas.delete("all")
            self.canvas.config(scrollregion=(0, 0, W, H))   # 先更新，滑块比例才跟新缩放一致
            self.canvas.update_idletasks()
            self.canvas.create_image(0, 0, anchor="nw", image=self._photo, tags="sign")

            # 以左上角为焦点重定位视口，避免缩放后露出大片灰色背景
            vw, vh = cw / new_zoom / float(W), ch / new_zoom / float(H)
            fx = min(max(fx0, 0.0), max(1.0 - vw, 0.0)) if vw < 1 else 0.0
            fy = min(max(fy0, 0.0), max(1.0 - vh, 0.0)) if vh < 1 else 0.0
            self.canvas.xview_moveto(fx)
            self.canvas.yview_moveto(fy)
            # 提示必须在滚动定位之后画，并用原图坐标，才会跟图片一起滚动
            self._paint_tip()
        except Exception as e:
            import traceback
            traceback.print_exc()
            self.canvas.delete("all")
            self.canvas.create_text(40, H - 130, anchor="nw",
                                    text="预览渲染失败：%s" % e,
                                    fill=TIP_COLOR, font=tip_tkfont(TIP_CN_SIZE))
        finally:
            self._rendering = False

    # ---------- 保存 ----------
    def save(self):
        if self.preview_img is None:
            self.refresh()
        if self.preview_img is None:
            return
        # 默认存到 exe/脚本同级目录，避免打包后落到系统临时目录里找不到
        init_dir = app_dir() if os.path.isdir(app_dir()) else None
        path = filedialog.asksaveasfilename(
            title="保存交通指路标志",
            defaultextension=".png",
            filetypes=[("PNG 图片", "*.png"), ("JPEG 图片", "*.jpg"), ("所有文件", "*.*")],
            initialdir=init_dir,
            initialfile="traffic_sign.png",
        )
        if not path:
            return
        try:
            if path.lower().endswith((".jpg", ".jpeg")):
                self.preview_img.convert("RGB").save(path, quality=95, dpi=(300, 300))
            else:
                self.preview_img.save(path, dpi=(300, 300))
            messagebox.showinfo("保存成功", "已保存到：\n%s\n分辨率：%d×%d" % (path, W, H))
        except Exception as e:
            messagebox.showerror("保存失败", str(e))


def main():
    # 兜底：打包后(-w 无控制台)若启动阶段抛异常，弹窗提示而不是静默闪退
    try:
        root = tk.Tk()
        try:
            ttk.Style().theme_use("clam")
        except Exception:
            pass
        App(root)
        root.mainloop()
    except Exception:
        err = traceback.format_exc()
        try:
            _tk = tk.Tk()
            _tk.withdraw()
            messagebox.showerror("程序启动失败",
                                 "运行时发生错误：\n\n%s" % err)
            _tk.destroy()
        except Exception:
            print(err)


if __name__ == "__main__":
    main()
