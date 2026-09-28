module BillingHooks
  extend ActiveSupport::Concern

  included do
    def helper
      :helped
    end
  end

  class_methods do
    def build
      new
    end
  end
end
