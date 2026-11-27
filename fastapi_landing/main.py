import csv
import mimetypes
import os
import shutil
import time
from datetime import datetime
from fastapi import FastAPI, Request, Form, UploadFile, File, Depends, HTTPException, status
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.middleware.sessions import SessionMiddleware
from passlib.context import CryptContext

os.chdir(os.path.dirname(os.path.abspath(__file__)))
mimetypes.add_type("image/svg+xml", ".svg")

app = FastAPI()

SESSION_TIMEOUT = 300

os.makedirs("static/avatars", exist_ok=True)
os.makedirs("static/factions", exist_ok=True)
os.makedirs("templates", exist_ok=True)
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

USERS_FILE = "users.csv"
DATA_FILE = "data.csv"
LOGS_FILE = "logs"

DATA_FIELDS = [
    "id", "name", "symbol_img", "main_img", "capital",
    "characters", "strengths", "weaknesses", "role_in_story"
]


def save_uploaded_file(upload_file: UploadFile, folder: str, prefix: str) -> str:
    if upload_file and upload_file.filename:
        ext = os.path.splitext(upload_file.filename)
        filename = f"{prefix}_{int(time.time() * 1000)}{ext}"
        file_location = f"static/{folder}/{filename}"
        with open(file_location, "wb") as buffer:
            shutil.copyfileobj(upload_file.file, buffer)
        return f"/{file_location}"
    return ""


def init_files():
    if not os.path.exists(USERS_FILE):
        with open(USERS_FILE, mode="w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["username", "hashed_password", "avatar", "role"])

    defaults = [
        ("wei_sym.svg", 100, 100, "#2c3e50", "#ffffff", 28, "Вэй"),
        ("wei_main.svg", 800, 260, "#34495e", "#f8e5b5", 36, "Северное царство Вэй (曹魏)"),
        ("shu_sym.svg", 100, 100, "#27ae60", "#ffffff", 28, "Шу"),
        ("shu_main.svg", 800, 260, "#1e8449", "#f8e5b5", 36, "Царство Шу-Хань в горах Сычуани (蜀漢)"),
        ("wu_sym.svg", 100, 100, "#c0392b", "#ffffff", 28, "У"),
        ("wu_main.svg", 800, 260, "#922b21", "#f8e5b5", 36, "Речное царство Восточное У (東吳)"),
    ]
    for fname, w, h, bg, fg, fsize, text in defaults:
        fpath = f"static/factions/{fname}"
        if not os.path.exists(fpath):
            with open(fpath, "w", encoding="utf-8") as sf:
                sf.write(
                    f'<svg xmlns="http://w3.org" width="{w}" height="{h}">'
                    f'<rect width="{w}" height="{h}" fill="{bg}"/>'
                    f'<text x="50%" y="54%" font-size="{fsize}" fill="{fg}" '
                    f'text-anchor="middle" font-family="Georgia, serif">{text}</text></svg>'
                )

    if not os.path.exists(DATA_FILE):
        with open(DATA_FILE, mode="w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=DATA_FIELDS)
            writer.writeheader()
            writer.writerows([
                {
                    "id": "1",
                    "name": "Царство Вэй (曹魏)",
                    "symbol_img": "/static/factions/wei_sym.svg",
                    "main_img": "/static/factions/wei_main.svg",
                    "capital": "Лоян / Сюйчан (Северный Китай, бассейн реки Хуанхэ)",
                    "characters": "Цао Цао, Цао Пэй, Сыма И, Сяхоу Дунь, Дянь Вэй, Чжан Ляо",
                    "strengths": "Огромные людские и экономические ресурсы, сильнейшая кавалерия, прагматизм, талантливые полководцы и управленцы.",
                    "weaknesses": "Внутренние интриги при дворе, недоверие Цао Цао к подчинённым, узурпация власти кланом Сыма.",
                    "role_in_story": "Главный антагонист в глазах традиционной конфуцианской морали романа; наиболее могущественная сила, фактически объединившая север и заложившая основу для династии Цзинь."
                },
                {
                    "id": "2",
                    "name": "Царство Шу-Хань (蜀漢)",
                    "symbol_img": "/static/factions/shu_sym.svg",
                    "main_img": "/static/factions/shu_main.svg",
                    "capital": "Чэнду (провинция Сычуань, Юго-Западный Китай)",
                    "characters": "Лю Бэй, Гуань Юй, Чжан Фэй, Чжугэ Лян, Чжао Юнь, Ма Чао, Хуан Чжун",
                    "strengths": "Моральный авторитет (наследники династии Хань), гений стратега Чжугэ Ляна, непобедимые «Пять тигриных генералов», неприступный горный рельеф.",
                    "weaknesses": "Малое население и слабая экономика, труднопроходимые пути снабжения, эмоциональные ошибки правителей (поход Лю Бэя ради мести).",
                    "role_in_story": "Центральные протагонисты романа. Символизируют верность, братство («Клятва в Персиковом саду»), долг и благородную, но обречённую борьбу за восстановление законной династии."
                },
                {
                    "id": "3",
                    "name": "Царство У (東吳)",
                    "symbol_img": "/static/factions/wu_sym.svg",
                    "main_img": "/static/factions/wu_main.svg",
                    "capital": "Цзянье (совр. Нанкин, земли Цзяннань к югу от Янцзы)",
                    "characters": "Сунь Цзянь, Сунь Цэ, Сунь Цюань, Чжоу Юй, Лу Су, Люй Мэн, Лу Сюнь",
                    "strengths": "Сильнейший речной флот, естественный барьер реки Янцзы, гибкая дипломатия, сплочённость местных аристократических кланов.",
                    "weaknesses": "Сложности при ведении наступательных сухопутных кампаний на севере, внутренние распри наследников в поздний период правления Сунь Цюаня.",
                    "role_in_story": "Третья сила и мастер баланса. Выступают то союзниками Шу (битва у Красной скалы), то их противниками (захват провинции Цзинчжоу и гибель Гуань Юя), не давая никому единолично захватить Поднебесную."
                }
            ])


init_files()


def write_log(username: str, action: str):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(LOGS_FILE, mode="a", encoding="utf-8") as f:
        f.write(f"[{timestamp}] Пользователь: {username} | Действие: {action}\n")


def get_users():
    with open(USERS_FILE, mode="r", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def get_user(username: str):
    for user in get_users():
        if user["username"] == username:
            return user
    return None


def save_user(username: str, hashed_password: str, avatar: str, role: str):
    with open(USERS_FILE, mode="a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([username, hashed_password, avatar, role])


def update_user_avatar(username: str, new_avatar: str):
    users = get_users()
    for user in users:
        if user["username"] == username:
            user["avatar"] = new_avatar
    with open(USERS_FILE, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["username", "hashed_password", "avatar", "role"])
        writer.writeheader()
        writer.writerows(users)


def get_factions():
    with open(DATA_FILE, mode="r", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def save_factions(factions):
    with open(DATA_FILE, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=DATA_FIELDS)
        writer.writeheader()
        writer.writerows(factions)


@app.middleware("http")
async def session_and_logging_middleware(request: Request, call_next):
    path = request.url.path
    if not path.startswith("/static"):
        username = request.session.get("username")
        last_activity = request.session.get("last_activity")

        if username and last_activity:
            if time.time() - last_activity > SESSION_TIMEOUT:
                write_log(username, "Сессия истекла по таймауту (5 минут)")
                request.session.clear()
                username = None
            else:
                request.session["last_activity"] = time.time()

        actor = username if username else "Неавторизованный"
        write_log(actor, f"Переход на страницу {path} [{request.method}]")

    response = await call_next(request)
    return response


def get_current_user(request: Request):
    username = request.session.get("username")
    if not username:
        return None
    return get_user(username)


@app.exception_handler(404)
async def custom_404_handler(request: Request, exc: HTTPException):
    user = get_current_user(request)
    return templates.TemplateResponse(request, "404.html", {"user": user}, status_code=404)

@app.get("/auth", response_class=HTMLResponse)
async def auth_page(request: Request, error: str = None):
    if get_current_user(request):
        return RedirectResponse(url="/", status_code=status.HTTP_302_FOUND)
    return templates.TemplateResponse(request, "auth.html", {"user": None, "error": error})


@app.post("/login")
async def login(request: Request, username: str = Form(...), password: str = Form(...)):
    user = get_user(username)
    if not user or not pwd_context.verify(password, user["hashed_password"]):
        write_log("Неавторизованный", f"Неудачная попытка входа под логином '{username}'")
        return templates.TemplateResponse(request, "auth.html", {
            "user": None,
            "error": "Неверный логин или пароль"
        })

    request.session["username"] = user["username"]
    request.session["last_activity"] = time.time()
    write_log(user["username"], "Успешный вход в систему")
    return RedirectResponse(url="/", status_code=status.HTTP_302_FOUND)


@app.post("/register")
async def register(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    avatar: UploadFile = File(None)
):
    if get_user(username):
        return templates.TemplateResponse(request, "auth.html", {
            "user": None,
            "error": "Пользователь с таким логином уже существует"
        })

    avatar_path = save_uploaded_file(avatar, "avatars", username) or "/static/factions/wei_sym.svg"
    role = "admin" if len(get_users()) == 0 else "reader"
    hashed_pw = pwd_context.hash(password)
    save_user(username, hashed_pw, avatar_path, role)

    request.session["username"] = username
    request.session["last_activity"] = time.time()
    write_log(username, f"Регистрация нового аккаунта с ролью '{role}'")
    return RedirectResponse(url="/", status_code=status.HTTP_302_FOUND)


@app.get("/logout")
async def logout(request: Request):
    username = request.session.get("username", "Неавторизованный")
    write_log(username, "Выход из системы")
    request.session.clear()
    return RedirectResponse(url="/auth", status_code=status.HTTP_302_FOUND)


@app.get("/", response_class=HTMLResponse)
async def index(request: Request, user: dict = Depends(get_current_user)):
    if not user:
        return RedirectResponse(url="/auth", status_code=status.HTTP_302_FOUND)

    factions = get_factions()
    return templates.TemplateResponse(request, "index.html", {
        "user": user,
        "factions": factions
    })


@app.get("/profile", response_class=HTMLResponse)
async def profile_page(request: Request, user: dict = Depends(get_current_user)):
    if not user:
        return RedirectResponse(url="/auth", status_code=status.HTTP_302_FOUND)
    return templates.TemplateResponse(request, "profile.html", {"user": user})


@app.post("/profile/avatar")
async def change_avatar(
    avatar: UploadFile = File(...),
    user: dict = Depends(get_current_user)
):
    if not user:
        return RedirectResponse(url="/auth", status_code=status.HTTP_302_FOUND)

    avatar_path = save_uploaded_file(avatar, "avatars", user["username"])
    if avatar_path:
        update_user_avatar(user["username"], avatar_path)
        write_log(user["username"], "Обновил аватар профиля")

    return RedirectResponse(url="/profile", status_code=status.HTTP_302_FOUND)


@app.get("/admin", response_class=HTMLResponse)
async def admin_page(request: Request, user: dict = Depends(get_current_user)):
    if not user:
        return RedirectResponse(url="/auth", status_code=status.HTTP_302_FOUND)
    if user["role"] != "admin":
        write_log(user["username"], "Попытка несанкционированного доступа в /admin")
        raise HTTPException(status_code=403, detail="Доступ запрещен. Только для администраторов.")

    factions = get_factions()
    return templates.TemplateResponse(request, "admin.html", {
        "user": user,
        "factions": factions
    })


@app.post("/admin/add")
async def add_faction(
    name: str = Form(...),
    capital: str = Form(...),
    characters: str = Form(...),
    strengths: str = Form(...),
    weaknesses: str = Form(...),
    role_in_story: str = Form(...),
    symbol_file: UploadFile = File(None),
    main_file: UploadFile = File(None),
    user: dict = Depends(get_current_user)
):
    if not user or user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Доступ запрещен")

    factions = get_factions()
    new_id = str(max([int(f["id"]) for f in factions], default=0) + 1)

    symbol_path = save_uploaded_file(symbol_file, "factions", f"sym_{new_id}") or "/static/factions/wei_sym.svg"
    main_path = save_uploaded_file(main_file, "factions", f"main_{new_id}") or "/static/factions/wei_main.svg"

    factions.append({
        "id": new_id,
        "name": name,
        "symbol_img": symbol_path,
        "main_img": main_path,
        "capital": capital,
        "characters": characters,
        "strengths": strengths,
        "weaknesses": weaknesses,
        "role_in_story": role_in_story
    })
    save_factions(factions)
    write_log(user["username"], f"Добавил фракцию: '{name}'")
    return RedirectResponse(url="/admin", status_code=status.HTTP_302_FOUND)


@app.post("/admin/edit/{faction_id}")
async def edit_faction(
    faction_id: str,
    name: str = Form(...),
    capital: str = Form(...),
    characters: str = Form(...),
    strengths: str = Form(...),
    weaknesses: str = Form(...),
    role_in_story: str = Form(...),
    symbol_file: UploadFile = File(None),
    main_file: UploadFile = File(None),
    user: dict = Depends(get_current_user)
):
    if not user or user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Доступ запрещен")

    factions = get_factions()
    for f in factions:
        if f["id"] == faction_id:
            f["name"] = name
            f["capital"] = capital
            f["characters"] = characters
            f["strengths"] = strengths
            f["weaknesses"] = weaknesses
            f["role_in_story"] = role_in_story

            new_symbol = save_uploaded_file(symbol_file, "factions", f"sym_{faction_id}")
            if new_symbol:
                f["symbol_img"] = new_symbol

            new_main = save_uploaded_file(main_file, "factions", f"main_{faction_id}")
            if new_main:
                f["main_img"] = new_main
            break

    save_factions(factions)
    write_log(user["username"], f"Изменил фракцию ID {faction_id} ('{name}')")
    return RedirectResponse(url="/admin", status_code=status.HTTP_302_FOUND)


@app.post("/admin/delete/{faction_id}")
async def delete_faction(faction_id: str, user: dict = Depends(get_current_user)):
    if not user or user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Доступ запрещен")

    factions = [f for f in get_factions() if f["id"] != faction_id]
    save_factions(factions)
    write_log(user["username"], f"Удалил фракцию ID {faction_id}")
    return RedirectResponse(url="/admin", status_code=status.HTTP_302_FOUND)


app.add_middleware(
    SessionMiddleware,
    secret_key="super-secret-key-three-kingdoms",
    max_age=SESSION_TIMEOUT
)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8443,
        ssl_keyfile="key.pem",
        ssl_certfile="cert.pem",
        reload=True
    )
