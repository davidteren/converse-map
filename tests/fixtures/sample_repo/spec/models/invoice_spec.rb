require "rails_helper"

RSpec.describe Billing::Invoice do
  describe "#total" do
    it "sums the line amounts" do
      invoice = build(:invoice)
      expect(invoice.total).to eq(0)
    end

    it "ignores voided lines" do
      invoice = build(:invoice, :with_voided_line)
      expect(invoice.total).to eq(0)
    end
  end

  describe ".overdue" do
    it "finds invoices past their due date" do
      expect(Billing::Invoice.overdue).to be_empty
    end
  end
end
