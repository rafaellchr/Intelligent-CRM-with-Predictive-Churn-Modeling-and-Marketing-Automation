import TelegramBot from "node-telegram-bot-api"
import dotenv from "dotenv"

dotenv.config()

const bot = new TelegramBot(process.env.BOT_TOKEN, { polling: false })

export async function sendBroadcast(message) {
  const chatId = process.env.TELEGRAM_CHAT_ID
  try {
    await bot.sendMessage(chatId, message)
    console.log("✅ Pesan berhasil dikirim:", message)
  } catch (err) {
    console.error("❌ Gagal kirim pesan:", err.message)
  }
}
