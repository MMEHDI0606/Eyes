# 👁️ Eyes - Mastodon Journalist Feed

A real-time, categorized news feed powered by Mastodon. follow journalists, filter by topic, and search through your news archive.

## ✨ Features

- **Real-time Feed**: Automatically updates every 30 seconds to show the latest news.
- **Smart Categorization**: Automatically classifies posts into **Tech, Politics, Business, Science, Sports, Fitness, Entertainment**, and **Local** news.
- **Keyword filtering**: Filter your feed instantly by category without reloading.
- **Search & Archive**: Search your timeline with keyword queries and filter by date.
- **Cross-Platform**: Works on Android, iOS, and Web.

## 🛠️ Tech Stack

- **Backend**: FastAPI (Python), Mastodon.py, Pycountry
- **Frontend**: Expo (React Native), TypeScript, React Navigation
- **Design**: Custom Glassmorphic UI

## 🚀 Getting Started

### Prerequisites

- Python 3.8+
- Node.js & npm
- An active Mastodon account with an Access Token

### 1. Backend Setup

Navigate to the `backend` directory and install dependencies:

```bash
cd backend
pip install -r requirements.txt
```

Run the server:

```bash
uvicorn main:app --reload --port 8000
```

The API will be available at `http://localhost:8000`.

### 2. Frontend Setup

Open a new terminal, navigate to the `frontend` directory, and install dependencies:

```bash
cd frontend
npm install
```

Start the Expo app:

```bash
npx expo start
```

- Press `a` to run on Android Emulator.
- Press `w` to run in Web Browser.
- Scan the QR code to run on a physical device.

> **Note for Physical Devices**: If running on a physical phone, ensure your phone and computer are on the same Wi-Fi. Update `frontend/constants/Config.ts` with your computer's local IP address (currently set to `192.168.100.165` for Android).

## 📱 Usage

- **Home Tab**: View your news feed. Tap the category chips at the top to filter stories.
- **Search Tab**: Switch to the "Search & Archive" tab to search for specific topics or filter news by date.

## 📂 Project Structure

```
/
├── backend/            # FastAPI Server
│   ├── main.py         # API Endpoints & Classification Logicok 
│   └── requirements.txt
├── frontend/           # Expo React Native App
│   ├── app/            # Screens (File-based routing)
│   ├── components/     # UI Components (PostItem, CategoryFilter)
│   └── constants/      # Config & Theme
└── main.py             # Original script for following journalists
```
