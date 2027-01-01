"""Create a throwaway ES256 signing key and the local API keys. Nothing here is a real credential."""

import json, base64, time, os, secrets
from cryptography.hazmat.primitives.asymmetric import ec
from jose import jwt

S = os.environ["AEOS_TT_STATE"]  # keys and results live outside the repository
k = ec.generate_private_key(ec.SECP256R1())
n = k.private_numbers()
p = n.public_numbers
b = lambda i: base64.urlsafe_b64encode(i.to_bytes(32, "big")).rstrip(b"=").decode()
pub = dict(kty="EC", crv="P-256", alg="ES256", use="sig", kid="local-test-key", x=b(p.x), y=b(p.y))
prv = {**{a: v for a, v in pub.items() if a != "use"}, "d": b(n.private_value), "key_ops": ["sign", "verify"]}
now = int(time.time())
mk = lambda r: jwt.encode(
    dict(role=r, iss="supabase", iat=now, exp=now + 86400),
    prv,
    algorithm="ES256",
    headers={"kid": pub["kid"]},
)
env = dict(
    JWK_PRIV=json.dumps([prv], separators=(",", ":")),
    JWKS=json.dumps({"keys": [pub]}, separators=(",", ":")),
    ANON=mk("anon"),
    SERVICE=mk("service_role"),
    PGPW=secrets.token_hex(16),
    LEGACY=secrets.token_hex(32),
)
fd = os.open(S + "/local.env", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
os.write(fd, "".join(f"{a}='{v}'\n" for a, v in env.items()).encode())
