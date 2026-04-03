# -*- coding: utf-8 -*-
import json
import urllib2      # IronPython’s built-in HTTP client
import ssl
import os

API_URL = os.getenv("MMREG_API", "http://127.0.0.1:5000/query")

# disable cert checks on localhost
_ctx = ssl.create_default_context()
_ctx.check_hostname = False
_ctx.verify_mode    = ssl.CERT_NONE

def ask_api(question, tags, context=None):
    """
    Sends your compliance question + tags to the FastAPI /query endpoint
    and returns the 'response' field from the JSON reply.
    """
    payload = {
        "query":   question,
        "tags":    list(tags),
        "context": context or {}
    }
    body = json.dumps(payload)

    req = urllib2.Request(
        API_URL,
        body,
        {"Content-Type": "application/json"}
    )

    try:
        resp = urllib2.urlopen(req, context=_ctx, timeout=30)
        data = resp.read()
        return json.loads(data)["response"]
    except urllib2.HTTPError as e:
        return "HTTP %d – %s" % (e.code, e.reason)
    except Exception as e:
        return "Could not reach API: %s" % e
