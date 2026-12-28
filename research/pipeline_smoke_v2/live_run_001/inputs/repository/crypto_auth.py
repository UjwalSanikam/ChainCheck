# SYNTHETIC STATIC-ANALYSIS FIXTURE; never execute this source.
from cryptography.hazmat.primitives import hashes
from Crypto.Cipher import AES
def encrypt(data):
    return AES.new(data, AES.MODE_GCM)
