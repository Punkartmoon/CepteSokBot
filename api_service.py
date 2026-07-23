def _generate_session_id(self):
    return f"{uuid.uuid4()}-{uuid.uuid4()}"

def _get_common_headers(self):
    return {
        'x-platform': 'ANDROID',
        'x-ui-version': '4ea4b51',
        'accept-language': 'tr',
        'x-ecommerce-deviceid': self.device_id,
        'x-ecommerce-sid': self.session_id,
        'x-app-version': '353',
        'user-agent': f"Mozilla/5.0 (Linux; Android {self.device['os_version']}; {self.device['device_model']}) AppleWebKit/537.36",
        'accept': 'application/json',
        'content-type': 'application/json',
        'origin': 'https://giris.ec.sokmarket.com.tr',
    }

def auth_type(self):
    try:
        headers = self._get_common_headers()
        headers['referer'] = 'https://giris.ec.sokmarket.com.tr/otp-login'
        
        response = requests.post(
            f"{API_BASE_AUTH}/auth-type",
            json={
                'clientId': 'buyer-android',
                'redirectUri': 'https://giris.ec.sokmarket.com.tr/authorized',
                'scope': 'app',
                'captchaAction': 'generate_login_otp'
            },
            headers=headers,
            timeout=10
        )
        return response.status_code == 200
    except:
        return False

def generate_otp(self, phone_number):
    try:
        headers = self._get_common_headers()
        headers['referer'] = 'https://giris.ec.sokmarket.com.tr/otp-login'
        
        response = requests.post(
            f"{API_BASE_AUTH}/otp/generate",
            json={
                'clientId': 'buyer-android',
                'phoneNumber': phone_number,
                'captchaToken': '',
                'captchaAction': 'generate_login_otp',
                'reCaptchaV2': False
            },
            headers=headers,
            timeout=10
        )
        return response.json() if response.status_code == 200 else None
    except:
        return None

def login_with_otp(self, phone_number, otp_code, verification_id):
    try:
        headers = self._get_common_headers()
        headers['referer'] = 'https://giris.ec.sokmarket.com.tr/verify-otp-login'
        
        response = requests.post(
            f"{API_BASE_AUTH}/otp/login",
            json={
                'clientId': 'buyer-android',
                'redirectUri': 'https://giris.ec.sokmarket.com.tr/authorized',
                'scope': 'app',
                'phoneNumber': phone_number,
                'otpCode': otp_code,
                'verificationId': verification_id,
                'reCaptchaV2': False,
                'captchaToken': '',
                'captchaAction': 'verify_otp'
            },
            headers=headers,
            timeout=10
        )
        return response.json().get('code') if response.status_code == 200 else None
    except:
        return None

def exchange_token(self, authorization_code):
    try:
        headers = {
            'Authorization': f'Bearer {authorization_code}',
            'X-Ecommerce-Device': self.device['brand'],
            'X-Ecommerce-DeviceModel': self.device['device_model'],
            'X-Platform': 'ANDROID',
            'X-Ecommerce-Deviceid': self.device_id,
            'X-Ecommerce-Sid': self.session_id,
            'Content-Type': 'application/x-www-form-urlencoded',
        }
        
        data = {
            'code': authorization_code,
            'grant_type': 'authorization_code',
            'scope': 'app',
            'redirect_uri': 'https://giris.ec.sokmarket.com.tr/authorized',
            'client_id': 'buyer-android'
        }
        
        response = requests.post(
            f"{API_BASE_BUYER}/auth/token",
            data=data,
            headers=headers,
            timeout=10
        )
        return response.json() if response.status_code == 200 else None
    except:
        return None

def get_qr_code(self, access_token):
    try:
        headers = {
            'Authorization': f'Bearer {access_token}',
            'X-Platform': 'ANDROID',
            'X-Ecommerce-Device': self.device['brand'],
            'X-Ecommerce-DeviceModel': self.device['device_model'],
            'Accept': 'application/json'
        }
        
        response = requests.get(
            f"{API_BASE_BUYER}/v1/buyers/qr-code",
            headers=headers,
            timeout=10
        )
        
        if response.status_code == 200:
            data = response.json()
            for key in ['code', 'qrCode', 'qr_code', 'data']:
                if key in data:
                    return data[key] if isinstance(data[key], str) else str(data[key])
            return str(data)
        return None
    except:
        return None
