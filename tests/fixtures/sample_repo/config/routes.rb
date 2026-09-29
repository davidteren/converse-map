Rails.application.routes.draw do
  root "invoices#index"

  resources :invoices do
    member do
      post :send_reminder
    end
  end

  resources :sellers, only: %i[index show]
  get "health", to: "health#show"
end
