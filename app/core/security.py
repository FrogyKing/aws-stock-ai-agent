import urllib.request
import json
from jose import jwk, jwt
from jose.utils import base64url_decode
import time
from fastapi import HTTPException, Security, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.core.config import settings
import logging

logger = logging.getLogger(__name__)

security = HTTPBearer()

# Caching the keys
keys_cache = None

def get_cognito_public_keys():
    """Fetches the public keys from AWS Cognito for JWT verification."""
    global keys_cache
    if keys_cache:
        return keys_cache
        
    region = settings.aws_region
    pool_id = settings.cognito_user_pool_id
    
    if not pool_id:
        logger.warning("COGNITO_USER_POOL_ID is not configured. Authentication will fail.")
        return []

    keys_url = f'https://cognito-idp.{region}.amazonaws.com/{pool_id}/.well-known/jwks.json'
    
    try:
        with urllib.request.urlopen(keys_url) as f:
            response = f.read()
            keys_cache = json.loads(response.decode('utf-8'))['keys']
            return keys_cache
    except Exception as e:
        logger.error(f"Failed to fetch Cognito keys: {str(e)}")
        return []

def get_current_user(credentials: HTTPAuthorizationCredentials = Security(security)):
    """
    Validates the bearer token against AWS Cognito public keys.
    Returns the parsed token payload if valid.
    """
    token = credentials.credentials
    keys = get_cognito_public_keys()
    
    if not keys:
         raise HTTPException(status_code=500, detail="Authentication configuration error")

    try:
        # get the kid from the headers prior to verification
        headers = jwt.get_unverified_headers(token)
        kid = headers['kid']
        
        # search for the kid in the downloaded public keys
        key_index = -1
        for i in range(len(keys)):
            if kid == keys[i]['kid']:
                key_index = i
                break
                
        if key_index == -1:
            raise HTTPException(status_code=401, detail="Public key not found in jwks.json")
            
        # construct the public key
        public_key = jwk.construct(keys[key_index])
        
        # get the last two sections of the token,
        # message and signature (encoded in base64)
        message, encoded_signature = str(token).rsplit('.', 1)
        
        # decode the signature
        decoded_signature = base64url_decode(encoded_signature.encode('utf-8'))
        
        # verify the signature
        if not public_key.verify(message.encode("utf8"), decoded_signature):
            raise HTTPException(status_code=401, detail="Signature verification failed")
            
        logger.debug("Signature successfully verified")
        
        # since we passed the verification, we can now safely
        # use the unverified claims
        claims = jwt.get_unverified_claims(token)
        
        # additionally we can verify the token expiration
        if time.time() > claims['exp']:
            raise HTTPException(status_code=401, detail="Token is expired")
            
        # verify the audience
        if 'client_id' in claims:
            # It's an Access Token
            if settings.cognito_client_id and claims['client_id'] != settings.cognito_client_id:
                raise HTTPException(status_code=401, detail="Token was not issued for this client")
        elif 'aud' in claims:
            # It's an ID Token
             if settings.cognito_client_id and claims['aud'] != settings.cognito_client_id:
                raise HTTPException(status_code=401, detail="Token was not issued for this client")
        
        return claims
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error validating token: {str(e)}")
        raise HTTPException(status_code=401, detail="Invalid authentication credentials")
