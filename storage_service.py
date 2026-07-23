import json
import os
import time

STORAGE_FILE = 'accounts.json'

class StorageService:
    def __init__(self):
        self.load_data()
    
    def load_data(self):
        if os.path.exists(STORAGE_FILE):
            with open(STORAGE_FILE, 'r', encoding='utf-8') as f:
                self.accounts = json.load(f)
        else:
            self.accounts = []
    
    def save_data(self):
        with open(STORAGE_FILE, 'w', encoding='utf-8') as f:
            json.dump(self.accounts, f, ensure_ascii=False, indent=2)
    
    def add_account(self, phone, account_name, access_token, refresh_token, expires_in):
        account_id = str(int(time.time() * 1000))
        existing = next((a for a in self.accounts if a['phone'] == phone), None)
        if existing:
            existing.update({'account_name': account_name, 'access_token': access_token, 'refresh_token': refresh_token, 'expires_at': time.time() + expires_in})
        else:
            self.accounts.append({'id': account_id, 'phone': phone, 'account_name': account_name, 'access_token': access_token, 'refresh_token': refresh_token, 'expires_at': time.time() + expires_in})
        self.save_data()
    
    def get_all_accounts(self):
        self.load_data()
        return self.accounts
    
    def delete_account(self, account_id):
        self.accounts = [a for a in self.accounts if a['id'] != account_id]
        self.save_data()