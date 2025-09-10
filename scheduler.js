import cron from 'node-cron'
import { sendBroadcast } from './telegram.js'
import { getCustomerData, predictChurn } from './ml.js'

// Jalanin tiap hari jam 9 pagi
cron.schedule('0 9 * * *', async () => {
  console.log("🚀 Running churn prediction job...")

  // Ambil data customer dari Supabase
  const customers = await getCustomerData()

  // Prediksi siapa yg berpotensi churn
  const churnList = predictChurn(customers)

  // Buat pesan broadcast
  const message = `🔔 Laporan harian:\n${churnList.length} customer berpotensi churn hari ini.`

  // Kirim ke Telegram
  await sendBroadcast(message)
})
