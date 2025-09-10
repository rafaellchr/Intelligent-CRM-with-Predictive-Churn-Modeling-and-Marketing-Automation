import TelegramBot from 'node-telegram-bot-api'
import dotenv from 'dotenv'

dotenv.config()

const bot = new TelegramBot(process.env.8398008932:AAE-Q7AQNP5udTIPwNjZyry-8_ucLrft8GY, { polling: false })

export async function sendBroadcast(message) {
  const chatId = process.env.7090594891  // ID group/channel
  await bot.sendMessage(chatId, message)
}
