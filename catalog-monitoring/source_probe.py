"""Independent DNS/TLS/HTTP probes and SHA-256 evidence for configured catalog sources."""
from __future__ import annotations
import argparse, hashlib, json, socket, ssl, time
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen

def probe(source: dict, timeout: int = 15) -> dict:
    url=source.get("url")
    base={"id":source["id"],"name":source["name"],"url":url,"required":source.get("required",False),
          "owner_confirmed":source.get("owner_confirmed",False),"checked_at":datetime.now(timezone.utc).isoformat(),
          "dns":{"status":"not_run"},"tls":{"status":"not_run"},"http":{"status":"not_run"},"download":{"status":"not_applicable"}}
    if not url:
        base["overall"]="unconfigured"; base["reason"]="Exact source URL not supplied; no guessed URL was tested."
        return base
    parsed=urlparse(url); host=parsed.hostname
    if parsed.scheme!="https" or not host:
        base["overall"]="invalid_config"; base["reason"]="Only explicit HTTPS source URLs are accepted."; return base
    try:
        infos=socket.getaddrinfo(host,parsed.port or 443,type=socket.SOCK_STREAM)
        base["dns"]={"status":"ok","addresses":sorted({x[4][0] for x in infos})}
    except Exception as e:
        base["dns"]={"status":"failed","error":f"{type(e).__name__}: {e}"}
        base["overall"]="dns_failed"; return base
    try:
        ctx=ssl.create_default_context()
        with socket.create_connection((host,parsed.port or 443),timeout=timeout) as raw:
            with ctx.wrap_socket(raw,server_hostname=host) as tls:
                cert=tls.getpeercert()
                base["tls"]={"status":"ok","version":tls.version(),"cipher":tls.cipher()[0] if tls.cipher() else None,
                             "subject":cert.get("subject"),"not_after":cert.get("notAfter")}
    except Exception as e:
        base["tls"]={"status":"failed","error":f"{type(e).__name__}: {e}"}
        base["overall"]="tls_failed"; return base
    try:
        headers={"User-Agent":"CatalogMonitoringHealthCheck/1.0"}
        if source.get("type") in ("pdf","image"): headers["Range"]="bytes=0-1048575"
        req=Request(url,headers=headers)
        with urlopen(req,timeout=timeout) as r:
            body=r.read(10_000_001)
            declared=r.headers.get("Content-Length")
            complete=(len(body)<=10_000_000 and (declared is None or int(declared)==len(body)) and r.status!=206)
            base["http"]={"status":"ok" if 200<=r.status<400 else "failed","status_code":r.status,
                          "content_type":r.headers.get("Content-Type"),"content_length":declared,
                          "final_url":r.geturl(),"response_bytes_sampled":len(body),
                          "response_sha256":hashlib.sha256(body).hexdigest(),
                          "response_hash_complete":complete}
            if source.get("type")=="pdf":
                base["download"]={"status":"ok" if body.startswith(b"%PDF-") else "invalid_content",
                                  "bytes_sampled":len(body),"sample_sha256":hashlib.sha256(body).hexdigest(),
                                  "pdf_signature_valid":body.startswith(b"%PDF-")}
            elif source.get("type")=="image":
                signatures={
                    "jpeg":body.startswith(b"\xff\xd8\xff"),
                    "png":body.startswith(b"\x89PNG\r\n\x1a\n"),
                    "gif":body.startswith((b"GIF87a",b"GIF89a")),
                    "webp":len(body)>=12 and body[:4]==b"RIFF" and body[8:12]==b"WEBP",
                    "avif":len(body)>=12 and body[4:8]==b"ftyp" and body[8:12] in (b"avif",b"avis")
                }
                image_format=next((k for k,v in signatures.items() if v),None)
                valid_image=bool(image_format) and r.headers.get("Content-Type","").lower().startswith("image/")
                base["download"]={"status":"ok" if valid_image else "invalid_content",
                                  "bytes_sampled":len(body),"sample_sha256":hashlib.sha256(body).hexdigest(),
                                  "image_signature_valid":valid_image,"image_format":image_format,
                                  "content_type":r.headers.get("Content-Type")}
    except HTTPError as e:
        base["http"]={"status":"failed","status_code":e.code,"reason":str(e.reason)}
    except Exception as e:
        base["http"]={"status":"failed","error":f"{type(e).__name__}: {e}"}
    base["overall"]="healthy" if base["http"]["status"]=="ok" and base["download"]["status"] in ("not_applicable","ok") else "http_or_content_failed"
    return base

def main():
    p=argparse.ArgumentParser(); p.add_argument("--sources",default="catalog-monitoring/sources.json"); p.add_argument("--output",default="catalog-source-probes.json"); a=p.parse_args()
    cfg=json.loads(Path(a.sources).read_text(encoding="utf-8")); results=[probe(s) for s in cfg["sources"]]
    out={"checked_at":datetime.now(timezone.utc).isoformat(),"results":results}
    Path(a.output).write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    for r in results: print(f'{r["id"]}: {r["overall"]} DNS={r["dns"]["status"]} TLS={r["tls"]["status"]} HTTP={r["http"]["status"]}')
    required=[r for r in results if r["required"]]
    raise SystemExit(1 if any(r["overall"]!="healthy" for r in required) else 0)
if __name__=="__main__": main()
