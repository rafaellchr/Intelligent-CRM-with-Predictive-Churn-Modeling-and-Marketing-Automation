import dotenv from "dotenv"
import path from "path"
import { fileURLToPath } from "url"

// Biar tau path file saat ini
const __filename = fileURLToPath(import.meta.url)
const __dirname = path.dirname(__filename)

// Load .env dengan path manual
dotenv.config({ path: path.join(__dirname, ".env") })

console.log("BOT_TOKEN:", process.env.BOT_TOKEN)
console.log("CHAT_ID:", process.env.TELEGRAM_CHAT_ID)
