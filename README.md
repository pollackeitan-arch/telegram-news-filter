# Telegram News Filter Bot

בוט טלגרם שמאזין לערוצי חדשות ומעביר הודעות לקבוצת יעד תוך סינון כפילויות באמצעות Gemini AI.

## תכונות

- האזנה לערוצי חדשות מרובים
- זיהוי כפילויות חכם עם Gemini AI
- סינון הודעות זהות לפי תוכן ומדיה
- שמירת היסטוריה של 24 שעות
- עיצוב הודעות עם זיהוי מקור

## ערוצי מקור

- @AbuAliExpress (אבו עלי אקספרס)
- @amit_segal (עמית סגל)
- @NewsIL_telegram (חדשות ישראל בטלגרם)

## התקנה מקומית

### 1. שכפול הפרויקט

```bash
git clone https://github.com/YOUR_USERNAME/telegram-news-filter.git
cd telegram-news-filter
```

### 2. התקנת תלויות

```bash
pip install -r requirements.txt
```

### 3. הגדרת משתני סביבה

Windows CMD:
```cmd
set BOT_TOKEN=your_bot_token_here
set GEMINI_API_KEY=your_gemini_api_key_here
set TARGET_CHAT_ID=your_chat_id_here
```

Windows PowerShell:
```powershell
$env:BOT_TOKEN="your_bot_token_here"
$env:GEMINI_API_KEY="your_gemini_api_key_here"
$env:TARGET_CHAT_ID="your_chat_id_here"
```

Linux/Mac:
```bash
export BOT_TOKEN=your_bot_token_here
export GEMINI_API_KEY=your_gemini_api_key_here
export TARGET_CHAT_ID=your_chat_id_here
```

### 4. מציאת Chat ID של הקבוצה

1. הוסף את הבוט לקבוצת "News filter"
2. תן לבוט הרשאות אדמין
3. הרץ את הסקריפט:

```bash
python get_chat_id.py
```

4. שלח הודעה בקבוצה
5. העתק את ה-Chat ID שמופיע

### 5. הרצת הבוט

```bash
python bot.py
```

## העלאה ל-Render

### שלב 1: העלאה ל-GitHub

```bash
# אתחול Git (אם עוד לא בוצע)
git init
git add .
git commit -m "Initial commit: Telegram news filter bot"

# יצירת ריפו ב-GitHub ודחיפה
git remote add origin https://github.com/YOUR_USERNAME/telegram-news-filter.git
git branch -M main
git push -u origin main
```

### שלב 2: יצירת שירות ב-Render

1. היכנס ל-[Render Dashboard](https://dashboard.render.com/)
2. לחץ על **New +** → **Background Worker**
3. חבר את חשבון GitHub שלך
4. בחר את הריפו `telegram-news-filter`

### שלב 3: הגדרות השירות

- **Name**: `telegram-news-filter`
- **Region**: בחר את הקרוב אליך
- **Branch**: `main`
- **Runtime**: `Python 3`
- **Build Command**: `pip install -r requirements.txt`
- **Start Command**: `python bot.py`

### שלב 4: משתני סביבה

ב-Environment הוסף:

| Key | Value |
|-----|-------|
| `BOT_TOKEN` | הטוקן של הבוט |
| `GEMINI_API_KEY` | מפתח API של Gemini |
| `TARGET_CHAT_ID` | ה-Chat ID של הקבוצה |

### שלב 5: יצירת השירות

לחץ על **Create Background Worker**

## מבנה הפרויקט

```
telegram-news-filter/
├── bot.py              # הקוד הראשי של הבוט
├── get_chat_id.py      # סקריפט למציאת Chat ID
├── requirements.txt    # תלויות Python
├── .gitignore         # קבצים להתעלמות ב-Git
└── README.md          # קובץ זה
```

## לוגיקת סינון

1. **הודעה חדשה** (אירוע שונה) → נשלחת עם 📰
2. **עדכון** (אותו אירוע + מידע חדש) → נשלחת עם 🔄
3. **מדיה חדשה** (אותו אירוע + אותו מידע + מדיה שונה) → נשלחת עם 📎
4. **כפילות מלאה** → מתעלמים

## פתרון בעיות

### הבוט לא מקבל הודעות מערוצים
- ודא שהבוט הוא אדמין בקבוצת היעד
- ודא שהבוט מוסף לערוצי המקור כמנוי (או שהערוצים ציבוריים)

### שגיאת Gemini
- הבוט עובר אוטומטית ל-Fallback של השוואת טקסט פשוטה
- בדוק שה-API Key תקין

### Chat ID לא עובד
- Chat ID של קבוצות הוא מספר שלילי
- ודא שהעתקת את המספר המלא כולל הסימן השלילי

## רישיון

MIT
