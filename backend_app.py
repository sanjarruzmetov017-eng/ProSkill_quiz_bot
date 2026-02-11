
"""
INSTRUCTIONS TO RUN:
1. Install dependencies: pip install fastapi uvicorn aiogram sqlalchemy psycopg2-binary
2. Set environment variables:
   export BOT_TOKEN='your_telegram_bot_token'
   export DATABASE_URL='postgresql://user:password@localhost:5432/quiz_db'
3. Run: python backend_app.py
"""

import os
import asyncio
import random
import logging
import secrets
import string
from typing import List, Optional
from datetime import datetime
from dotenv import load_dotenv
import bcrypt

load_dotenv()

from fastapi import FastAPI, HTTPException, Depends, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from fastapi.staticfiles import StaticFiles
from sqlalchemy import create_engine, Column, Integer, String, DateTime, ForeignKey, BigInteger
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.exc import OperationalError

from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command, CommandObject
from aiogram.types import WebAppInfo, InlineKeyboardMarkup, InlineKeyboardButton

# --- LOGGING SETUP ---
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# --- DATABASE SETUP (PostgreSQL) ---
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:password@localhost:5432/quiz_db")
ADMIN_IDS = [int(i.strip()) for i in os.getenv("ADMIN_IDS", "6395412600").split(",") if i.strip()]

# Ba'zi cloud platformalar 'postgres://' beradi, SQLAlchemy 'postgresql://' talab qiladi
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)

try:
    engine = create_engine(DATABASE_URL)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base = declarative_base()
except Exception as e:
    logger.error(f"DATABASE CONNECTION ERROR: {e}")
    raise

class DBUser(Base):
    __tablename__ = "users"
    user_id = Column(BigInteger, primary_key=True)
    username = Column(String, unique=True, nullable=True)
    password_hash = Column(String, nullable=True)
    unique_id = Column(String, unique=True, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

class DBWord(Base):
    __tablename__ = "words"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(BigInteger, ForeignKey("users.user_id"))
    en = Column(String)
    uz = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)

class DBStats(Base):
    __tablename__ = "stats"
    user_id = Column(BigInteger, primary_key=True)
    correct_count = Column(Integer, default=0)
    wrong_count = Column(Integer, default=0)
    streak = Column(Integer, default=0)
    best_streak = Column(Integer, default=0)

# Jadvallarni yaratish
try:
    Base.metadata.create_all(bind=engine)
    logger.info("Database tables synced successfully.")
except OperationalError as e:
    logger.error("Could not connect to PostgreSQL. Make sure the database exists and credentials are correct.")
    # Production-da bu yerda to'xtatish yoki local db ga o'tish mantiqi bo'lishi mumkin

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# --- SCHEMAS ---
class WordCreate(BaseModel):
    user_id: int
    en: str
    uz: str

class WordResponse(BaseModel):
    id: int
    en: str
    uz: str
    created_at: datetime

class AnswerRequest(BaseModel):
    user_id: int
    is_correct: bool

class RegisterRequest(BaseModel):
    telegram_user_id: int
    username: str
    password: str

class LoginRequest(BaseModel):
    username: str
    password: str

class AuthResponse(BaseModel):
    status: str
    user_id: int
    unique_id: str
    username: str

class BroadcastRequest(BaseModel):
    message: str
    admin_id: int
    photo_url: Optional[str] = None

def generate_unique_id():
    """USR-XXXXXX formatida unikal ID yaratadi"""
    chars = string.ascii_uppercase + string.digits
    random_part = ''.join(secrets.choice(chars) for _ in range(6))
    return f"USR-{random_part}"

def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))

# --- FASTAPI APP ---
app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- ADMIN ENDPOINTS ---
@app.get("/api/admin/stats")
async def get_admin_stats(user_id: int, db: Session = Depends(get_db)):
    if user_id not in ADMIN_IDS:
        raise HTTPException(status_code=403, detail="Forbidden: Admin access only")
    
    total_users = db.query(DBUser).count()
    total_words = db.query(DBWord).count()
    users_with_words = db.query(DBWord.user_id).distinct().count()
    
    return {
        "total_users": total_users,
        "total_words": total_words,
        "users_with_words": users_with_words,
        "active_rooms": len(battle_manager.active_rooms)
    }

@app.post("/api/admin/broadcast")
async def broadcast_message(req: BroadcastRequest, db: Session = Depends(get_db)):
    if req.admin_id not in ADMIN_IDS:
        raise HTTPException(status_code=403, detail="Forbidden: Admin access only")
    
    users = db.query(DBUser).all()
    count = 0
    for u in users:
        try:
            if req.photo_url:
                await bot.send_photo(u.user_id, req.photo_url, caption=req.message, parse_mode="Markdown")
            else:
                await bot.send_message(u.user_id, req.message, parse_mode="Markdown")
            count += 1
            await asyncio.sleep(0.05) # Prevent bot throttling
        except Exception as e:
            logger.error(f"Failed to send broadcast to {u.user_id}: {e}")
            
    return {"status": "success", "sent_count": count}

@app.get("/api/admin/users")
async def get_admin_users(user_id: int, db: Session = Depends(get_db)):
    if user_id not in ADMIN_IDS:
        raise HTTPException(status_code=403, detail="Forbidden: Admin access only")
    
    users = db.query(DBUser).order_by(DBUser.created_at.desc()).limit(100).all()
    result = []
    for u in users:
        words_count = db.query(DBWord).filter(DBWord.user_id == u.user_id).count()
        stats = db.query(DBStats).filter(DBStats.user_id == u.user_id).first()
        result.append({
            "user_id": u.user_id,
            "username": u.username,
            "password_hash": u.password_hash,
            "unique_id": u.unique_id,
            "created_at": u.created_at,
            "words_count": words_count,
            "correct_count": stats.correct_count if stats else 0
        })
    return result

@app.delete("/api/admin/users/{target_id}")
async def delete_user(target_id: int, admin_id: int, db: Session = Depends(get_db)):
    if admin_id not in ADMIN_IDS:
        raise HTTPException(status_code=403, detail="Forbidden: Admin access only")
    
    user = db.query(DBUser).filter(DBUser.user_id == target_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Cascade o'chirish (o'zi DB da ForeignKey cascade bo'lishi kerak, lekin ishonch uchun)
    db.query(DBWord).filter(DBWord.user_id == target_id).delete()
    db.query(DBStats).filter(DBStats.user_id == target_id).delete()
    db.delete(user)
    db.commit()
    
    return {"status": "success", "message": f"User {target_id} deleted"}


@app.post("/api/auth/register", response_model=AuthResponse)
def register(req: RegisterRequest, db: Session = Depends(get_db)):
    # Check if username already exists
    existing = db.query(DBUser).filter(DBUser.username == req.username).first()
    if existing:
        raise HTTPException(status_code=400, detail="Bu username allaqachon mavjud")
    
    # Check if user already registered with this telegram_id
    user = db.query(DBUser).filter(DBUser.user_id == req.telegram_user_id).first()
    if user and user.username:
        raise HTTPException(status_code=400, detail="Siz allaqachon ro'yxatdan o'tgansiz")
    
    # Generate unique ID
    unique_id = generate_unique_id()
    while db.query(DBUser).filter(DBUser.unique_id == unique_id).first():
        unique_id = generate_unique_id()
    
    if user:
        # Update existing user (created from word addition)
        user.username = req.username
        user.password_hash = hash_password(req.password)
        user.unique_id = unique_id
    else:
        # Create new user
        user = DBUser(
            user_id=req.telegram_user_id,
            username=req.username,
            password_hash=hash_password(req.password),
            unique_id=unique_id
        )
        db.add(user)
    
    db.commit()
    return AuthResponse(status="ok", user_id=user.user_id, unique_id=unique_id, username=req.username)


@app.post("/api/auth/login", response_model=AuthResponse)
def login(req: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(DBUser).filter(DBUser.username == req.username).first()
    if not user or not user.password_hash:
        raise HTTPException(status_code=401, detail="Username yoki parol noto'g'ri")
    
    if not verify_password(req.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Username yoki parol noto'g'ri")
    
    return AuthResponse(status="ok", user_id=user.user_id, unique_id=user.unique_id, username=user.username)


@app.get("/api/profile/{user_id}")
def get_profile(user_id: int, db: Session = Depends(get_db)):
    user = db.query(DBUser).filter(DBUser.user_id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="Foydalanuvchi topilmadi")
    
    stats = db.query(DBStats).filter(DBStats.user_id == user_id).first()
    word_count = db.query(DBWord).filter(DBWord.user_id == user_id).count()
    
    return {
        "username": user.username,
        "unique_id": user.unique_id,
        "created_at": user.created_at.isoformat() if user.created_at else None,
        "stats": {
            "correct": stats.correct_count if stats else 0,
            "wrong": stats.wrong_count if stats else 0,
            "streak": stats.streak if stats else 0,
            "bestStreak": stats.best_streak if stats else 0,
            "totalWords": word_count
        }
    }


@app.get("/api/leaderboard")
def get_leaderboard(user_id: int = None, db: Session = Depends(get_db)):
    """Get top 10 users by word count"""
    from sqlalchemy import func
    
    # Get word counts for all users with usernames
    word_counts = db.query(
        DBUser.user_id,
        DBUser.username,
        func.count(DBWord.id).label('word_count')
    ).outerjoin(DBWord, DBUser.user_id == DBWord.user_id) \
     .filter(DBUser.username.isnot(None)) \
     .group_by(DBUser.user_id, DBUser.username) \
     .order_by(func.count(DBWord.id).desc()) \
     .all()
    
    # Build leaderboard with ranks
    leaderboard = []
    current_user_rank = None
    current_user_words = 0
    
    for i, (uid, uname, wcount) in enumerate(word_counts):
        rank = i + 1
        if rank <= 50:
            leaderboard.append({
                "rank": rank,
                "username": uname,
                "word_count": wcount,
                "is_current_user": uid == user_id
            })
        if uid == user_id:
            current_user_rank = rank
            current_user_words = wcount
    
    return {
        "top_users": leaderboard,
        "current_user": {
            "rank": current_user_rank,
            "word_count": current_user_words
        } if current_user_rank else None,
        "total_users": len(word_counts)
    }

@app.post("/api/words")
def add_word(word: WordCreate, db: Session = Depends(get_db)):
    logger.info(f"Received API request to add word: {word}")
    user = db.query(DBUser).filter(DBUser.user_id == word.user_id).first()
    if not user:
        user = DBUser(user_id=word.user_id)
        db.add(user)
        db.commit()
    
    db_word = DBWord(user_id=word.user_id, en=word.en, uz=word.uz)
    db.add(db_word)
    db.commit()
    db.refresh(db_word)
    return {"status": "ok", "id": db_word.id}

@app.get("/api/words/list", response_model=List[WordResponse])
def list_words(user_id: int, db: Session = Depends(get_db)):
    return db.query(DBWord).filter(DBWord.user_id == user_id).order_by(DBWord.created_at.desc()).all()

@app.delete("/api/words/{word_id}")
def delete_word(word_id: int, user_id: int, db: Session = Depends(get_db)):
    db_word = db.query(DBWord).filter(DBWord.id == word_id, DBWord.user_id == user_id).first()
    if not db_word:
        raise HTTPException(status_code=404, detail="So'z topilmadi")
    db.delete(db_word)
    db.commit()
    return {"status": "deleted"}

@app.get("/api/stats")
def get_stats(user_id: int, db: Session = Depends(get_db)):
    stats = db.query(DBStats).filter(DBStats.user_id == user_id).first()
    word_count = db.query(DBWord).filter(DBWord.user_id == user_id).count()
    if not stats:
        return {"correct": 0, "wrong": 0, "streak": 0, "bestStreak": 0, "totalWords": word_count}
    return {
        "correct": stats.correct_count,
        "wrong": stats.wrong_count,
        "streak": stats.streak,
        "bestStreak": stats.best_streak,
        "totalWords": word_count
    }

@app.post("/api/quiz/answer")
def submit_answer(req: AnswerRequest, db: Session = Depends(get_db)):
    stats = db.query(DBStats).filter(DBStats.user_id == req.user_id).first()
    if not stats:
        stats = DBStats(user_id=req.user_id, correct_count=0, wrong_count=0, streak=0, best_streak=0)
        db.add(stats)
        db.flush() # Ensure fields are initialized
    
    if req.is_correct:
        stats.correct_count += 1
        stats.streak += 1
        if stats.streak > stats.best_streak:
            stats.best_streak = stats.streak
    else:
        stats.wrong_count += 1
        stats.streak = 0
    
    db.commit()
    db.refresh(stats)
    
    word_count = db.query(DBWord).filter(DBWord.user_id == req.user_id).count()
    return {
        "correct": stats.correct_count,
        "wrong": stats.wrong_count,
        "streak": stats.streak,
        "bestStreak": stats.best_streak,
        "totalWords": word_count
    }

# --- BATTLE REAL-TIME SYNC ---
class BattleRoom:
    def __init__(self, room_id: int):
        self.room_id = room_id
        self.players = {} # user_id: websocket
        self.ready_players = set() # set of user_ids
        self.started = False
        self.seed = random.randint(1000, 9999)
        logger.info(f"Room {room_id} created with seed {self.seed}")

class BattleManager:
    def __init__(self):
        self.active_rooms = {} # room_id (inviter_id): BattleRoom

    async def connect(self, websocket: WebSocket, room_id: int, user_id: int):
        await websocket.accept()
        if room_id not in self.active_rooms:
            self.active_rooms[room_id] = BattleRoom(room_id)
        
        room = self.active_rooms[room_id]
        room.players[user_id] = websocket
        
        # Reset readiness on reconnect to ensure fresh confirmation
        if user_id in room.ready_players:
            room.ready_players.remove(user_id)
            
        logger.info(f"User {user_id} connected to Room {room_id}. Total: {len(room.players)}")
        
        # Notify other players that someone joined
        for uid, ws in room.players.items():
            if uid != user_id:
                try:
                    await ws.send_json({"type": "player_joined", "user_id": user_id})
                except:
                    pass
        
        # Notify THIS player about existing players and their readiness
        if len(room.players) > 1:
            await websocket.send_json({"type": "opponent_present"})
            for uid in room.ready_players:
                if uid != user_id:
                    await websocket.send_json({"type": "player_ready", "user_id": uid})

    async def player_ready(self, room_id: int, user_id: int):
        if room_id in self.active_rooms:
            room = self.active_rooms[room_id]
            room.ready_players.add(user_id)
            logger.info(f"User {user_id} in Room {room_id} is READY. Ready players: {len(room.ready_players)}/{len(room.players)}")
            
            # Broadcast to all players that someone is ready (including counts)
            for uid, ws in room.players.items():
                try:
                    await ws.send_json({
                        "type": "player_ready", 
                        "user_id": user_id,
                        "ready_count": len(room.ready_players),
                        "total_count": len(room.players)
                    })
                except:
                    pass

            # Start if we have at least 2 players and ALL are ready
            if len(room.players) >= 2 and len(room.ready_players) >= len(room.players):
                await self.broadcast_start(room_id)

    async def disconnect(self, room_id: int, user_id: int):
        if room_id in self.active_rooms:
            room = self.active_rooms[room_id]
            if user_id in room.players:
                del room.players[user_id]
            if user_id in room.ready_players:
                room.ready_players.remove(user_id)
            
            if not room.players:
                del self.active_rooms[room_id]
                logger.info(f"Room {room_id} deleted.")
            else:
                room.started = False 
                logger.info(f"User {user_id} disconnected from Room {room_id}. 'started' reset.")

    async def broadcast_start(self, room_id: int):
        room = self.active_rooms.get(room_id)
        if room and not room.started:
            room.started = True
            logger.info(f"Broadcasting START to Room {room_id} with seed {room.seed}")
            for uid, ws in room.players.items():
                try:
                    await ws.send_json({
                        "type": "start_battle",
                        "seed": room.seed
                    })
                except:
                    pass

    async def share_result(self, room_id: int, user_id: int, correct: int, total: int):
        if room_id in self.active_rooms:
            room = self.active_rooms[room_id]
            logger.info(f"User {user_id} in Room {room_id} finished with {correct}/{total}")
            for uid, ws in room.players.items():
                if uid != user_id:
                    try:
                        await ws.send_json({
                            "type": "battle_result",
                            "user_id": user_id,
                            "correct": correct,
                            "total": total
                        })
                    except:
                        pass

battle_manager = BattleManager()

@app.websocket("/ws/battle/{room_id}/{user_id}")
async def websocket_endpoint(websocket: WebSocket, room_id: int, user_id: int):
    await battle_manager.connect(websocket, room_id, user_id)
    try:
        while True:
            data = await websocket.receive_json()
            msg_type = data.get("type")
            if msg_type == "ready":
                await battle_manager.player_ready(room_id, user_id)
            elif msg_type == "result":
                await battle_manager.share_result(
                    room_id, 
                    user_id, 
                    data.get("correct", 0), 
                    data.get("total", 0)
                )
    except WebSocketDisconnect:
        await battle_manager.disconnect(room_id, user_id)
    except Exception as e:
        logger.error(f"WS Exception for {user_id}: {e}")
        await battle_manager.disconnect(room_id, user_id)

# Serves the React frontend (must be built first with 'npm run build')
if os.path.exists("dist"):
    app.mount("/", StaticFiles(directory="dist", html=True), name="static")
else:
    logger.warning("Dist folder not found. Run 'npm run build' to serve the frontend.")

# --- TELEGRAM BOT ---
BOT_TOKEN = os.getenv("BOT_TOKEN", "YOUR_TOKEN_HERE")
WEB_APP_URL = os.getenv("WEB_APP_URL", "https://your-ngrok-url.ngrok-free.app")

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

@dp.message(Command("start"))
async def cmd_start(message: types.Message, command: CommandObject):
    logger.info(f"Received /start command from user {message.from_user.id}")
    try:
        args = command.args
        app_url = WEB_APP_URL
        
        # Agar start argument bo'lsa (masalan: duel_12345), uni URLga qo'shamiz
        if args and args.startswith("duel_"):
            app_url = f"{WEB_APP_URL}?duel={args}"
        
        logger.info(f"Preparing keyboard with URL: {app_url}")
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🚀 Ilovani ochish", web_app=WebAppInfo(url=app_url))]
        ])
        
        welcome_text = (
            "Xush kelibsiz! **ProSkill English Quiz** botiga a'zo bo'ldingiz. 📚\n\n"
            "O'zingiz so'z qo'shing va o'sha so'zlar bo'yicha test ishlang.\n"
        )
        
        if args and args.startswith("duel_"):
            welcome_text += "\n⚔️ **Duelga taklif qilindingiz!** Testni boshlash uchun pastdagi tugmani bosing."
        else:
            welcome_text += "Boshlash uchun pastdagi tugmani bosing!"

        logger.info(f"Sending response to {message.from_user.id}")
        await message.answer(
            welcome_text,
            parse_mode="Markdown",
            reply_markup=kb
        )
        logger.info(f"Response successfully sent to {message.from_user.id}")
    except Exception as e:
        logger.error(f"ERROR in cmd_start for user {message.from_user.id}: {e}", exc_info=True)

async def main_bot():
    logger.info("Bot polling starting...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    import uvicorn
    from multiprocessing import Process

    def run_fastapi():
        logger.info("FastAPI starting...")
        uvicorn.run(app, host="0.0.0.0", port=8000)

    p = Process(target=run_fastapi)
    p.start()
    
    asyncio.run(main_bot())
