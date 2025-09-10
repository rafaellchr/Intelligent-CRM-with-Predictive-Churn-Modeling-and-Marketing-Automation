import { DecisionTreeClassifier as DT } from 'ml-cart'

// Simple train function
export function trainModel(customers) {
  const X = []
  const y = []

  customers.forEach(c => {
    const recency = daysSince(c.last_purchase_date)
    const frequency = c.purchase_count
    const monetary = c.total_spent

    X.push([recency, frequency, monetary])

    // Label churn sederhana (misalnya >30 hari tanpa beli → churn)
    y.push(recency > 30 ? 1 : 0)
  })

  const model = new DT()
  model.train(X, y)

  return model
}

// Helper hitung hari sejak last purchase
function daysSince(dateString) {
  const now = new Date()
  const last = new Date(dateString)
  return Math.floor((now - last) / (1000 * 60 * 60 * 24))
}
