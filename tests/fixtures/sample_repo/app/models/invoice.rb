module Billing
  class Invoice < ApplicationRecord
    belongs_to :seller
    before_save :stamp_total

    # Sum of the line amounts, in cents.
    def total
      lines.sum(&:amount)
    end

    def self.overdue
      where("due_on < ?", Date.today)
    end

    def stamp_total = self.total_cents = total

    private def secret_helper
      :secret
    end

    class << self
      def build_from(order)
        new(seller: order.seller)
      end
    end

    scope :paid, -> { where(paid: true) }
  end
end
