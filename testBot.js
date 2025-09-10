import dotenv from "dotenv"
dotenv.config()
import { sendBroadcast } from "./telegram.js"

dotenv.config()

console.log("BOT_TOKEN:", process.env.BOT_TOKEN)
console.log("CHAT_ID:", process.env.TELEGRAM_CHAT_ID)

async function main() {
  await sendBroadcast("HAIIIIIIIIII STELLI LUCUUUUUUUUUUUUUUUUUUUUUUUUUUUUUU")
}

main()
