# This file is auto-generated from the current state of the database.

ActiveRecord::Schema[8.0].define(version: 2026_09_01_000000) do
  create_table "invoices", force: :cascade do |t|
    t.bigint "seller_id", null: false
    t.bigint "buyer_id"
    t.integer "total_cents", default: 0
    t.date "due_on"
  end

  create_table "sellers", force: :cascade do |t|
    t.string "name", null: false
    t.string "email"
    t.boolean "active", default: true
  end

  add_foreign_key "invoices", "sellers"
  add_foreign_key "invoices", "sellers", column: "buyer_id"
end
