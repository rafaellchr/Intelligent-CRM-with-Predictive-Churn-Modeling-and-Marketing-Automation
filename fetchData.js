import { supabase } from './supabaseClient.js'

export async function getCustomers() {
  const { data, error } = await supabase
    .from('customers')
    .select('created_at, nama_lengkap, nomor_hp, menu_yang_dipesan, jumlah')

  if (error) {
    console.error(error)
    return []
  }

  return data
}
