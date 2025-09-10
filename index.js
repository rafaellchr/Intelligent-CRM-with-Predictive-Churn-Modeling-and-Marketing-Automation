import cron from 'node-cron'
import { getCustomers } from './fetchData.js'
import { trainModel } from './churnModel.js'
import { sendBroadcast } from './telegramBot.js'

async function runJob() {
  console.log('🚀 Mulai prediksi churn...')

  const customers = await getCustomers()
  const model = trainModel(customers)

  // Prediksi tiap customer
  customers.forEach(c => {
    const recency = Math.floor((new Date() - new Date(c.last_purchase_date)) / (1000*60*60*24))
    const sample = [recency, c.purchase_count, c.total_spent]

    const pred = model.predict([sample])
    if (pred[0] === 1) {
      sendBroadcast(`⚠️ Customer ${c.name} berpotensi churn!`)
    }
  })
}

// Jalanin tiap hari jam 9 pagi
cron.schedule('0 9 * * *', runJob)
