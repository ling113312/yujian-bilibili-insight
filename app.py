# -*- coding: utf-8 -*-
"""
舆见 · B站评论区舆情洞察与热点百宝箱
Python 标准库提供 JSON API，并托管 frontend/dist 的 React + Ant Design H5。
抓取走 B站 WBI 签名接口，分析走大模型(OpenAI 兼容) + 规则兜底。
运行: python app.py   打开 http://127.0.0.1:7860
"""
import os
import re
import sys
import json
import time
import html
import math
import random
import hashlib
import mimetypes
import sqlite3
import threading
import urllib.parse
import urllib.request
import urllib.error
import webbrowser
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

if getattr(sys, "frozen", False):
    BASE_DIR = os.path.dirname(os.path.abspath(sys.executable))
    RESOURCE_DIR = getattr(sys, "_MEIPASS", BASE_DIR)
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    RESOURCE_DIR = BASE_DIR
DATA_DIR = os.environ.get("YUJIAN_DATA_DIR", BASE_DIR)
os.makedirs(DATA_DIR, exist_ok=True)
DB_PATH = os.path.join(DATA_DIR, "yujian.db")
DIST_DIR = os.path.join(RESOURCE_DIR, "frontend", "dist")
if not os.path.isdir(DIST_DIR):
    DIST_DIR = os.path.join(BASE_DIR, "frontend", "dist")
PORT = int(os.environ.get("PORT", "7860"))
HOST = os.environ.get("HOST", "0.0.0.0")

STATE = {
    "raw": [], "clean": [], "stats": None, "analysis": None,
    "meta": {}, "status": "", "chat": None, "cfg": {},
    "status_kind": "ok", "active_tab": "insight",
    "hot": None, "hot_status": "", "hot_status_kind": "ok",
    "hot_cfg": {}, "hot_pick": None,
    "trace": [], "hot_trace": [],
}
LOCK = threading.Lock()


def add_trace(trace_key, step, status, detail):
    """Record the observable Reason/Act/Observe/Answer chain for one run."""
    try:
        with LOCK:
            STATE.setdefault(trace_key, []).append({
                "step": step, "status": status, "detail": str(detail or "")[:180],
                "time": datetime.now().strftime("%H:%M:%S"),
            })
    except Exception:
        pass
LAST_LLM_ERR = {"msg": ""}

# PaperCSS official dist (GitHub papercss/papercss master/dist/paper.min.css, ISC).
# Google Fonts @import removed for offline/local-first use; component CSS is unchanged.
PAPER_CSS = r"""html{--primary:#41403e;--secondary:#0b74d5;--success:#86a361;--warning:#ddcd45;--danger:#a7342d;--muted:#868e96;--primary-light:#cdcccb;--secondary-light:#d8ebfd;--success-light:#d5dfc8;--warning-light:#f5f0c6;--danger-light:#f0cbc9;--muted-light:#e6e7e9;--primary-dark:#000;--secondary-dark:#000;--success-dark:#374427;--warning-dark:#746a15;--danger-dark:#000;--muted-dark:#313538;--primary-light-10:#5b5a57;--secondary-light-10:#208ef3;--success-light-10:#9fb681;--warning-light-10:#e5d970;--danger-light-10:#cb453c;--muted-light-10:#a1a8ae;--primary-dark-10:#272625;--secondary-dark-10:#085aa5;--success-dark-10:#4a5a35;--warning-dark-10:#746a15;--danger-dark-10:#7f2722;--muted-dark-10:#6c757d;--primary-shaded-50:#c1c0bd;--primary-shaded-70:#f2f2f2;--white-dark:rgba(0,0,0,0.03);--white-dark-light-80:hsla(0,0%,80%,0.03);--light-dark:rgba(0,0,0,0.7);--white:#fff;--main-background:#fff;--main-background-light:#fff;--primary-text:#272625;--secondary-text:#085aa5;--success-text:#4a5a35;--warning-text:#746a15;--danger-text:#7f2722;--muted-text:#6c757d;--primary-inverse:#fff}html,html.dark{--black:#000;--shadow-color-regular:rgba(0,0,0,0.2);--shadow-color-hover:rgba(0,0,0,0.3)}html.dark{--primary:#fff;--secondary:#5595ce;--success:#70c272;--warning:#d4c252;--danger:#df4c57;--muted:#868e96;--primary-light:#fff;--secondary-light:#69a1d4;--success-light:#82ca84;--warning-light:#d9c966;--danger-light:#e3626b;--muted-light:#949ba2;--primary-dark:grey;--secondary-dark:#1f476b;--success-dark:#265927;--warning-dark:#71651c;--danger-dark:#7c161e;--muted-dark:#313538;--primary-light-10:#fff;--secondary-light-10:#7daed9;--success-light-10:#94d195;--warning-light-10:#ded07b;--danger-light-10:#e77780;--muted-light-10:#a1a8ae;--primary-dark-10:#e6e6e6;--secondary-dark-10:#367cba;--success-dark-10:#4cb34f;--warning-dark-10:#c3ae30;--danger-dark-10:#d22633;--muted-dark-10:#6c757d;--primary-shaded-50:#343332;--primary-shaded-70:#2f2e2d;--white-dark:hsla(0,0%,100%,0.03);--white-dark-light-80:hsla(0,0%,100%,0.03);--light-dark:hsla(0,0%,100%,0.7);--white:#fff;--main-background:#41403e;--main-background-light:#c1c0bd;--primary-text:#41403e;--secondary-text:#1f476b;--success-text:#265927;--warning-text:#71651c;--danger-text:#7c161e;--muted-text:#949ba2;--primary-inverse:#41403e}.text-primary{color:#41403e;color:var(--primary)}.background-primary{background-color:#41403e;background-color:var(--primary-light)}.text-secondary{color:#41403e;color:var(--secondary)}.background-secondary{background-color:#41403e;background-color:var(--secondary-light)}.text-success{color:#41403e;color:var(--success)}.background-success{background-color:#41403e;background-color:var(--success-light)}.text-warning{color:#41403e;color:var(--warning)}.background-warning{background-color:#41403e;background-color:var(--warning-light)}.text-danger{color:#41403e;color:var(--danger)}.background-danger{background-color:#41403e;background-color:var(--danger-light)}.text-muted{color:#41403e;color:var(--muted)}.background-muted{background-color:#41403e;background-color:var(--muted-light)}
/*! normalize.css v7.0.0 | MIT License | github.com/necolas/normalize.css */html{line-height:1.15;-ms-text-size-adjust:100%;-webkit-text-size-adjust:100%}body{margin:0}article,aside,footer,header,nav,section{display:block}h1{font-size:2em;margin:.67em 0}figcaption,figure,main{display:block}figure{margin:1em 40px}hr{box-sizing:content-box;height:0;overflow:visible}pre{font-family:monospace,monospace;font-size:1em}a{background-color:transparent;-webkit-text-decoration-skip:objects}abbr[title]{border-bottom:none;text-decoration:underline;-webkit-text-decoration:underline dotted;text-decoration:underline dotted}b,strong{font-weight:inherit;font-weight:bolder}code,kbd,samp{font-family:monospace,monospace;font-size:1em}dfn{font-style:italic}mark{background-color:#ff0;color:#000}small{font-size:80%}sub,sup{font-size:75%;line-height:0;position:relative;vertical-align:baseline}sub{bottom:-.25em}sup{top:-.5em}audio,video{display:inline-block}audio:not([controls]){display:none;height:0}img{border-style:none}svg:not(:root){overflow:hidden}button,input,optgroup,select,textarea{font-family:sans-serif;font-size:100%;line-height:1.15;margin:0}button,input{overflow:visible}button,select{text-transform:none}[type=reset],[type=submit],button,html [type=button]{-webkit-appearance:button}[type=button]::-moz-focus-inner,[type=reset]::-moz-focus-inner,[type=submit]::-moz-focus-inner,button::-moz-focus-inner{border-style:none;padding:0}[type=button]:-moz-focusring,[type=reset]:-moz-focusring,[type=submit]:-moz-focusring,button:-moz-focusring{outline:1px dotted ButtonText}fieldset{padding:.35em .75em .625em}legend{box-sizing:border-box;color:inherit;display:table;max-width:100%;padding:0;white-space:normal}progress{display:inline-block;vertical-align:baseline}textarea{overflow:auto}[type=checkbox],[type=radio]{box-sizing:border-box;padding:0}[type=number]::-webkit-inner-spin-button,[type=number]::-webkit-outer-spin-button{height:auto}[type=search]{-webkit-appearance:textfield;outline-offset:-2px}[type=search]::-webkit-search-cancel-button,[type=search]::-webkit-search-decoration{-webkit-appearance:none}::-webkit-file-upload-button{-webkit-appearance:button;font:inherit}details,menu{display:block}summary{display:list-item}canvas{display:inline-block}[hidden],template{display:none}html{box-sizing:border-box}*,:after,:before{box-sizing:inherit}.container.container-xs{max-width:480px}.container.container-sm{max-width:768px}.container.container-md{max-width:992px}.container.container-lg{max-width:1200px}.section{margin-bottom:2rem;margin-top:1rem;word-wrap:break-word}.section:after{color:#8f8d89;content:"~~~";display:block;font-size:1.5rem;position:relative;text-align:center}hr{border:0}hr:after{color:#8f8d89;content:"~~~";display:block;font-size:1.5rem;position:relative;text-align:center;top:-.75rem}.paper{background-color:#41403e;background-color:var(--main-background);border:1px solid #cdcccb;box-shadow:-1px 5px 35px -9px rgba(0,0,0,.2);margin-bottom:1rem;margin-top:1rem;padding:2rem}@media only screen and (max-width:480px){.paper{margin-bottom:0;margin-top:0;padding:1rem;width:100%}}.row{display:flex;flex-flow:row wrap;margin-bottom:1rem;margin-left:auto;margin-right:auto}.row.flex-right{justify-content:flex-end}.row.flex-center{justify-content:center}.row.flex-edges{justify-content:space-between}.row.flex-spaces{justify-content:space-around}.row.flex-top{align-items:flex-start}.row.flex-middle{align-items:center}.row.flex-bottom{align-items:flex-end}.col{padding:1rem}@media only screen and (max-width:768px){.col{flex:0 0 100%;max-width:100%}}.col-fill{flex:1 1 0;width:auto}@media only screen and (min-width:0){.col-1{flex:0 0 8.3333333333%;max-width:8.3333333333%}.col-2{flex:0 0 16.6666666667%;max-width:16.6666666667%}.col-3{flex:0 0 25%;max-width:25%}.col-4{flex:0 0 33.3333333333%;max-width:33.3333333333%}.col-5{flex:0 0 41.6666666667%;max-width:41.6666666667%}.col-6{flex:0 0 50%;max-width:50%}.col-7{flex:0 0 58.3333333333%;max-width:58.3333333333%}.col-8{flex:0 0 66.6666666667%;max-width:66.6666666667%}.col-9{flex:0 0 75%;max-width:75%}.col-10{flex:0 0 83.3333333333%;max-width:83.3333333333%}.col-11{flex:0 0 91.6666666667%;max-width:91.6666666667%}.col-12{flex:0 0 100%;max-width:100%}}@media only screen and (min-width:480px){.xs-1{flex:0 0 8.3333333333%;max-width:8.3333333333%}.xs-2{flex:0 0 16.6666666667%;max-width:16.6666666667%}.xs-3{flex:0 0 25%;max-width:25%}.xs-4{flex:0 0 33.3333333333%;max-width:33.3333333333%}.xs-5{flex:0 0 41.6666666667%;max-width:41.6666666667%}.xs-6{flex:0 0 50%;max-width:50%}.xs-7{flex:0 0 58.3333333333%;max-width:58.3333333333%}.xs-8{flex:0 0 66.6666666667%;max-width:66.6666666667%}.xs-9{flex:0 0 75%;max-width:75%}.xs-10{flex:0 0 83.3333333333%;max-width:83.3333333333%}.xs-11{flex:0 0 91.6666666667%;max-width:91.6666666667%}.xs-12{flex:0 0 100%;max-width:100%}}@media only screen and (min-width:768px){.sm-1{flex:0 0 8.3333333333%;max-width:8.3333333333%}.sm-2{flex:0 0 16.6666666667%;max-width:16.6666666667%}.sm-3{flex:0 0 25%;max-width:25%}.sm-4{flex:0 0 33.3333333333%;max-width:33.3333333333%}.sm-5{flex:0 0 41.6666666667%;max-width:41.6666666667%}.sm-6{flex:0 0 50%;max-width:50%}.sm-7{flex:0 0 58.3333333333%;max-width:58.3333333333%}.sm-8{flex:0 0 66.6666666667%;max-width:66.6666666667%}.sm-9{flex:0 0 75%;max-width:75%}.sm-10{flex:0 0 83.3333333333%;max-width:83.3333333333%}.sm-11{flex:0 0 91.6666666667%;max-width:91.6666666667%}.sm-12{flex:0 0 100%;max-width:100%}}@media only screen and (min-width:992px){.md-1{flex:0 0 8.3333333333%;max-width:8.3333333333%}.md-2{flex:0 0 16.6666666667%;max-width:16.6666666667%}.md-3{flex:0 0 25%;max-width:25%}.md-4{flex:0 0 33.3333333333%;max-width:33.3333333333%}.md-5{flex:0 0 41.6666666667%;max-width:41.6666666667%}.md-6{flex:0 0 50%;max-width:50%}.md-7{flex:0 0 58.3333333333%;max-width:58.3333333333%}.md-8{flex:0 0 66.6666666667%;max-width:66.6666666667%}.md-9{flex:0 0 75%;max-width:75%}.md-10{flex:0 0 83.3333333333%;max-width:83.3333333333%}.md-11{flex:0 0 91.6666666667%;max-width:91.6666666667%}.md-12{flex:0 0 100%;max-width:100%}}@media only screen and (min-width:1200px){.lg-1{flex:0 0 8.3333333333%;max-width:8.3333333333%}.lg-2{flex:0 0 16.6666666667%;max-width:16.6666666667%}.lg-3{flex:0 0 25%;max-width:25%}.lg-4{flex:0 0 33.3333333333%;max-width:33.3333333333%}.lg-5{flex:0 0 41.6666666667%;max-width:41.6666666667%}.lg-6{flex:0 0 50%;max-width:50%}.lg-7{flex:0 0 58.3333333333%;max-width:58.3333333333%}.lg-8{flex:0 0 66.6666666667%;max-width:66.6666666667%}.lg-9{flex:0 0 75%;max-width:75%}.lg-10{flex:0 0 83.3333333333%;max-width:83.3333333333%}.lg-11{flex:0 0 91.6666666667%;max-width:91.6666666667%}.lg-12{flex:0 0 100%;max-width:100%}}.align-top{align-self:flex-start}.align-middle{align-self:center}.align-bottom{align-self:flex-end}.container{margin:0 auto;max-width:960px;position:relative;width:100%}@media only screen and (max-width:992px){.container{width:85%}}@media only screen and (max-width:480px){.container{width:90%}}code{color:#41403e;color:var(--secondary);background-color:#41403e;background-color:var(--primary-shaded-70)}code,kbd{border-radius:3px;font-size:80%;padding:2px 4px}kbd{color:#41403e;color:var(--primary-inverse);background-color:#41403e;background-color:var(--primary)}pre{background-color:#41403e;background-color:var(--primary-shaded-70);border-radius:3px;border:1px solid #41403e;border-color:var(--primary-shaded-50);font-size:80%;line-height:1.5;overflow-x:auto;padding:1em;word-break:break-all;word-wrap:break-word}pre,pre code{color:#41403e;color:var(--inverse-primary);display:block;white-space:pre}pre code{background:transparent;font-size:inherit;padding:initial}html{color:#41403e;color:var(--primary);font-size:20px}a,button,html,input,li,option,p,select,table,tbody,td,textarea,th,thead,tr{font-family:Neucha,sans-serif}h1,h2,h3,h4,h5,h6{font-family:Patrick Hand SC,sans-serif;font-weight:400}h1{font-size:4rem}h2{font-size:3rem}h3{font-size:2rem}h4{font-size:1.5rem}h5{font-size:1rem}h6{font-size:.8rem}.text-left{text-align:left}.text-center{text-align:center}.text-right{text-align:right}img{border-bottom-left-radius:15px 255px;border-bottom-right-radius:225px 15px;border-top-left-radius:255px 15px;border-top-right-radius:15px 225px;border:2px solid #41403e;border-color:var(--primary);display:block;height:auto;max-width:100%}img.float-left{float:left;margin:1rem 1rem 1rem 0}img.float-right{float:right;margin:1rem 0 1rem 1rem}img.no-responsive{display:initial;height:auto;max-width:none}img.no-border{border:0;border-radius:0}ol{list-style-type:decimal}ol ol{list-style-type:upper-alpha}ol ol ol{list-style-type:upper-roman}ol ol ol ol{list-style-type:lower-alpha}ol ol ol ol ol{list-style-type:lower-roman}ul{list-style:none;margin-left:0}ul li:before{content:"-"}ul li{text-indent:-7px}ul li .badge,ul li [popover-bottom]:after,ul li [popover-left]:after,ul li [popover-right]:after,ul li [popover-top]:after{text-indent:0}ul li:before{left:-7px;position:relative}ul ul li:before{content:"+"}ul ul ul li:before{content:"~"}ul ul ul ul li:before{content:"猡?}ul ul ul ul ul li:before{content:"鈦?}ul.inline li{display:inline;margin-left:5px}table{box-sizing:border-box;max-width:100%;overflow-x:auto;width:100%}@media only screen and (max-width:480px){table tbody tr td,table thead tr th{padding:2%}}table thead tr th{line-height:1.5;padding:8px;text-align:left;vertical-align:bottom}table tbody tr td{border-top:1px dashed #d9d9d8;line-height:1.5;padding:8px;vertical-align:top}table.table-hover tbody tr:hover{color:#41403e;color:var(--secondary)}table.table-alternating tbody tr:nth-of-type(2n){color:#82807c}.border{border:2px solid #41403e;border-color:var(--primary)}.border,.border-1,.child-borders>:nth-child(6n+1){border-bottom-left-radius:15px 255px;border-bottom-right-radius:225px 15px;border-top-left-radius:255px 15px;border-top-right-radius:15px 225px}.border-2,.child-borders>:nth-child(6n+2){border-bottom-left-radius:185px 25px;border-bottom-right-radius:20px 205px;border-top-left-radius:125px 25px;border-top-right-radius:10px 205px}.border-3,.child-borders>:nth-child(6n+3){border-bottom-left-radius:225px 15px;border-bottom-right-radius:15px 255px;border-top-left-radius:15px 225px;border-top-right-radius:255px 15px}.border-4,.child-borders>:nth-child(6n+4){border-bottom-left-radius:25px 115px;border-bottom-right-radius:155px 25px;border-top-left-radius:15px 225px;border-top-right-radius:25px 150px}.border-5,.child-borders>:nth-child(6n+5){border-bottom-left-radius:20px 115px;border-bottom-right-radius:15px 105px;border-top-left-radius:250px 15px;border-top-right-radius:25px 80px}.border-6,.child-borders>:nth-child(6n+6){border-bottom-left-radius:15px 225px;border-bottom-right-radius:20px 205px;border-top-left-radius:28px 125px;border-top-right-radius:100px 30px}.child-borders>*{border:2px solid #41403e;border-color:var(--primary)}.border-white{border-color:#41403e;border-color:var(--white)}.border-dotted{border-style:dotted}.border-dashed{border-style:dashed}.border-thick{border-width:5px}.border-primary{border-color:#41403e;border-color:var(--primary)}.border-secondary{border-color:#41403e;border-color:var(--secondary)}.border-success{border-color:#41403e;border-color:var(--success)}.border-warning{border-color:#41403e;border-color:var(--warning)}.border-danger{border-color:#41403e;border-color:var(--danger)}.border-muted{border-color:#41403e;border-color:var(--muted)}.shadow{transition:all 235ms ease 0s;box-shadow:15px 28px 25px -18px rgba(0,0,0,.2)}.shadow.shadow-large{transition:all 235ms ease 0s;box-shadow:20px 38px 34px -26px rgba(0,0,0,.2)}.shadow.shadow-small{transition:all 235ms ease 0s;box-shadow:10px 19px 17px -13px rgba(0,0,0,.2)}.shadow.shadow-hover:hover{transform:translate3d(0,2px,0);box-shadow:2px 8px 8px -5px rgba(0,0,0,.3)}.child-shadows>*{transition:all 235ms ease 0s;box-shadow:15px 28px 25px -18px rgba(0,0,0,.2)}.child-shadows .shadow-none{box-shadow:none}.child-shadows-hover>*{transition:all 235ms ease 0s;box-shadow:15px 28px 25px -18px rgba(0,0,0,.2)}.child-shadows-hover>:hover{transform:translate3d(0,2px,0);box-shadow:2px 8px 8px -5px rgba(0,0,0,.3)}.collapsible{display:flex;flex-direction:column}.collapsible:first-of-type{border-top:1px solid #41403e;border-top-color:var(--muted-light)}.collapsible .collapsible-body{background-color:#41403e;background-color:var(--white-dark-light-80);transition:all 235ms ease-in-out 0s;border-bottom:1px solid #41403e;border-bottom-color:var(--muted-light);margin:0;max-height:0;opacity:0;overflow:hidden;padding:0 .75rem}.collapsible>input{display:none}.collapsible>input:checked+label{color:#41403e;color:var(--primary)}.collapsible>input[id^=collapsible]:checked~div.collapsible-body{margin:0;max-height:960px;opacity:1;padding:.75rem}.collapsible>label{color:#41403e;color:var(--primary);border-bottom:1px solid #41403e;border-bottom-color:var(--muted-light);display:inline-block;font-weight:600;margin:0 0 -1px;padding:.75rem;text-align:center}.collapsible>label:hover{color:#41403e;color:var(--muted);cursor:pointer}.alert{border-bottom-left-radius:15px 255px;border-bottom-right-radius:225px 15px;border-top-left-radius:255px 15px;border-top-right-radius:15px 225px;border:2px solid #41403e;border-color:var(--primary);margin-bottom:20px;padding:15px;width:100%}.alert.dismissible{transition:all 235ms ease-in-out 0s;display:flex;justify-content:space-between;max-height:48rem;overflow:hidden}.alert .btn-close{transition:all 235ms ease-in-out 0s;color:#41403e;color:var(--primary-text);cursor:pointer;margin-left:.75rem}.alert .btn-close:active,.alert .btn-close:focus,.alert .btn-close:hover{color:#41403e;color:var(--primary-dark)}.alert-primary{background-color:#41403e;background-color:var(--primary-light);border-color:#41403e;border-color:var(--primary)}.alert-primary,.alert-primary .btn-close{color:#41403e;color:var(--primary-text)}.alert-primary .btn-close:active,.alert-primary .btn-close:focus,.alert-primary .btn-close:hover{color:#41403e;color:var(--primary-dark)}.alert-secondary{background-color:#41403e;background-color:var(--secondary-light);border-color:#41403e;border-color:var(--secondary)}.alert-secondary,.alert-secondary .btn-close{color:#41403e;color:var(--secondary-text)}.alert-secondary .btn-close:active,.alert-secondary .btn-close:focus,.alert-secondary .btn-close:hover{color:#41403e;color:var(--secondary-dark)}.alert-success{background-color:#41403e;background-color:var(--success-light);border-color:#41403e;border-color:var(--success)}.alert-success,.alert-success .btn-close{color:#41403e;color:var(--success-text)}.alert-success .btn-close:active,.alert-success .btn-close:focus,.alert-success .btn-close:hover{color:#41403e;color:var(--success-dark)}.alert-warning{background-color:#41403e;background-color:var(--warning-light);border-color:#41403e;border-color:var(--warning)}.alert-warning,.alert-warning .btn-close{color:#41403e;color:var(--warning-text)}.alert-warning .btn-close:active,.alert-warning .btn-close:focus,.alert-warning .btn-close:hover{color:#41403e;color:var(--warning-dark)}.alert-danger{background-color:#41403e;background-color:var(--danger-light);border-color:#41403e;border-color:var(--danger)}.alert-danger,.alert-danger .btn-close{color:#41403e;color:var(--danger-text)}.alert-danger .btn-close:active,.alert-danger .btn-close:focus,.alert-danger .btn-close:hover{color:#41403e;color:var(--danger-dark)}.alert-muted{background-color:#41403e;background-color:var(--muted-light);border-color:#41403e;border-color:var(--muted)}.alert-muted,.alert-muted .btn-close{color:#41403e;color:var(--muted-text)}.alert-muted .btn-close:active,.alert-muted .btn-close:focus,.alert-muted .btn-close:hover{color:#41403e;color:var(--muted-dark)}.alert-state{display:none}.alert-state:checked+.dismissible{border-width:0;margin:0;max-height:0;opacity:0;padding-bottom:0;padding-top:0}article .article-title{font-size:3rem}article .article-meta{color:#41403e;color:var(--muted-text);font-size:15px}article .article-meta a{color:#41403e;color:var(--muted-text);background-image:none}article .article-meta a:hover{color:#41403e;color:var(--light-dark)}article .text-lead{font-size:30px;line-height:1.3;margin:35px}article button:not(:first-of-type){margin-left:2rem}@media only screen and (max-width:480px){article button:not(:first-of-type){margin-left:0}}article p{line-height:1.6}.badge{border-bottom-left-radius:15px 255px;border-bottom-right-radius:225px 15px;border-top-left-radius:255px 15px;border-top-right-radius:15px 225px;color:#41403e;color:var(--white);background-color:#41403e;background-color:var(--muted);border:2px solid transparent;display:inline-block;font-size:75%;font-weight:700;line-height:1;padding:.25em .4em;text-align:center;vertical-align:baseline;white-space:nowrap}.badge.primary{background-color:#41403e;background-color:var(--primary)}.badge.secondary{background-color:#41403e;background-color:var(--secondary)}.badge.success{background-color:#41403e;background-color:var(--success)}.badge.warning{background-color:#41403e;background-color:var(--warning)}.badge.danger{background-color:#41403e;background-color:var(--danger)}.badge.muted{background-color:#41403e;background-color:var(--muted)}ul.breadcrumb{list-style:none;padding:10px 16px}ul.breadcrumb li{display:inline;font-size:20px}ul.breadcrumb li:before{content:""}ul.breadcrumb li a{color:#41403e;color:var(--secondary);background-image:none;text-decoration:none}ul.breadcrumb li a:hover{text-decoration:underline}ul.breadcrumb li+li:before{content:"/聽";padding:8px}.paper-btn,[type=button],button{border-bottom-left-radius:15px 255px;border-bottom-right-radius:225px 15px;border-top-left-radius:255px 15px;border-top-right-radius:15px 225px;transition:all 235ms ease 0s;box-shadow:15px 28px 25px -18px rgba(0,0,0,.2);transition:all 235ms ease-in-out 0s;color:#41403e;color:var(--primary);background-color:#41403e;background-color:var(--main-background);align-self:center;background-image:none;border:2px solid #41403e;border-color:var(--primary);cursor:pointer;display:inline-block;font-size:1rem;outline:none;padding:.75rem}@media only screen and (max-width:520px){.paper-btn,[type=button],button{display:inline-block;margin:0 auto 1rem;text-align:center}}.paper-btn.btn-large,[type=button].btn-large,button.btn-large{transition:all 235ms ease 0s;box-shadow:20px 38px 34px -26px rgba(0,0,0,.2);font-size:2rem;padding:1rem}.paper-btn.btn-small,[type=button].btn-small,button.btn-small{transition:all 235ms ease 0s;box-shadow:10px 19px 17px -13px rgba(0,0,0,.2);font-size:.75rem;padding:.5rem}.paper-btn.btn-block,[type=button].btn-block,button.btn-block{display:block;width:100%}.paper-btn:hover,[type=button]:hover,button:hover{transform:translate3d(0,2px,0);box-shadow:2px 8px 8px -5px rgba(0,0,0,.3)}.paper-btn:focus,[type=button]:focus,button:focus{border:2px solid #41403e;border-color:var(--secondary);box-shadow:2px 8px 4px -6px rgba(0,0,0,.3)}.paper-btn:active,[type=button]:active,button:active{border-color:rgba(0,0,0,.2);transition:none}.paper-btn.disabled,.paper-btn[disabled],[type=button].disabled,[type=button][disabled],button.disabled,button[disabled]{cursor:not-allowed;opacity:.5}a{color:#41403e;color:var(--secondary);background-image:linear-gradient(5deg,transparent 65%,#0b74d5 80%,transparent 90%),linear-gradient(165deg,transparent 5%,#0b74d5 15%,transparent 25%),linear-gradient(165deg,transparent 45%,#0b74d5 55%,transparent 65%),linear-gradient(15deg,transparent 25%,#0b74d5 35%,transparent 50%);background-position:0 90%;background-repeat:repeat-x;background-size:4px 3px}a,a:visited{text-decoration:none}a:visited{color:#41403e;color:var(--primary)}.paper-btn.btn-primary,[type=button].btn-primary,button.btn-primary{color:#41403e;color:var(--primary-text);background-color:#41403e;background-color:var(--primary-light);border-color:#41403e;border-color:var(--primary)}.paper-btn.btn-primary:hover:active,[type=button].btn-primary:hover:active,button.btn-primary:hover:active{background-color:#b4b3b0}.paper-btn.btn-secondary,[type=button].btn-secondary,button.btn-secondary{color:#41403e;color:var(--secondary-text);background-color:#41403e;background-color:var(--secondary-light);border-color:#41403e;border-color:var(--secondary)}.paper-btn.btn-secondary:hover:active,[type=button].btn-secondary:hover:active,button.btn-secondary:hover:active{background-color:#a7d3fa}.paper-btn.btn-success,[type=button].btn-success,button.btn-success{color:#41403e;color:var(--success-text);background-color:#41403e;background-color:var(--success-light);border-color:#41403e;border-color:var(--success)}.paper-btn.btn-success:hover:active,[type=button].btn-success:hover:active,button.btn-success:hover:active{background-color:#bccca8}.paper-btn.btn-warning,[type=button].btn-warning,button.btn-warning{color:#41403e;color:var(--warning-text);background-color:#41403e;background-color:var(--warning-light);border-color:#41403e;border-color:var(--warning)}.paper-btn.btn-warning:hover:active,[type=button].btn-warning:hover:active,button.btn-warning:hover:active{background-color:#ede49b}.paper-btn.btn-danger,[type=button].btn-danger,button.btn-danger{color:#41403e;color:var(--danger-text);background-color:#41403e;background-color:var(--danger-light);border-color:#41403e;border-color:var(--danger)}.paper-btn.btn-danger:hover:active,[type=button].btn-danger:hover:active,button.btn-danger:hover:active{background-color:#e6a5a1}.paper-btn.btn-muted,[type=button].btn-muted,button.btn-muted{color:#41403e;color:var(--muted-text);background-color:#41403e;background-color:var(--muted-light);border-color:#41403e;border-color:var(--muted)}.paper-btn.btn-muted:hover:active,[type=button].btn-muted:hover:active,button.btn-muted:hover:active{background-color:#caced1}.paper-btn.btn-primary-outline,[type=button].btn-primary-outline,button.btn-primary-outline{background-color:#41403e;background-color:var(--main-background);color:#41403e;color:var(--primary);border-color:#41403e;border-color:var(--primary)}.paper-btn.btn-primary-outline:hover,[type=button].btn-primary-outline:hover,button.btn-primary-outline:hover{background-color:#cdcccb}.paper-btn.btn-primary-outline:hover:active,[type=button].btn-primary-outline:hover:active,button.btn-primary-outline:hover:active{background-color:#b4b3b0}.paper-btn.btn-secondary-outline,[type=button].btn-secondary-outline,button.btn-secondary-outline{background-color:#41403e;background-color:var(--main-background);color:#41403e;color:var(--secondary);border-color:#41403e;border-color:var(--secondary)}.paper-btn.btn-secondary-outline:hover,[type=button].btn-secondary-outline:hover,button.btn-secondary-outline:hover{background-color:#d8ebfd}.paper-btn.btn-secondary-outline:hover:active,[type=button].btn-secondary-outline:hover:active,button.btn-secondary-outline:hover:active{background-color:#a7d3fa}.paper-btn.btn-success-outline,[type=button].btn-success-outline,button.btn-success-outline{background-color:#41403e;background-color:var(--main-background);color:#41403e;color:var(--success);border-color:#41403e;border-color:var(--success)}.paper-btn.btn-success-outline:hover,[type=button].btn-success-outline:hover,button.btn-success-outline:hover{background-color:#d5dfc8}.paper-btn.btn-success-outline:hover:active,[type=button].btn-success-outline:hover:active,button.btn-success-outline:hover:active{background-color:#bccca8}.paper-btn.btn-warning-outline,[type=button].btn-warning-outline,button.btn-warning-outline{background-color:#41403e;background-color:var(--main-background);color:#41403e;color:var(--warning);border-color:#41403e;border-color:var(--warning)}.paper-btn.btn-warning-outline:hover,[type=button].btn-warning-outline:hover,button.btn-warning-outline:hover{background-color:#f5f0c6}.paper-btn.btn-warning-outline:hover:active,[type=button].btn-warning-outline:hover:active,button.btn-warning-outline:hover:active{background-color:#ede49b}.paper-btn.btn-danger-outline,[type=button].btn-danger-outline,button.btn-danger-outline{background-color:#41403e;background-color:var(--main-background);color:#41403e;color:var(--danger);border-color:#41403e;border-color:var(--danger)}.paper-btn.btn-danger-outline:hover,[type=button].btn-danger-outline:hover,button.btn-danger-outline:hover{background-color:#f0cbc9}.paper-btn.btn-danger-outline:hover:active,[type=button].btn-danger-outline:hover:active,button.btn-danger-outline:hover:active{background-color:#e6a5a1}.paper-btn.btn-muted-outline,[type=button].btn-muted-outline,button.btn-muted-outline{background-color:#41403e;background-color:var(--main-background);color:#41403e;color:var(--muted);border-color:#41403e;border-color:var(--muted)}.paper-btn.btn-muted-outline:hover,[type=button].btn-muted-outline:hover,button.btn-muted-outline:hover{background-color:#e6e7e9}.paper-btn.btn-muted-outline:hover:active,[type=button].btn-muted-outline:hover:active,button.btn-muted-outline:hover:active{background-color:#caced1}.card{transition:all 235ms ease 0s;box-shadow:15px 28px 25px -18px rgba(0,0,0,.2);-webkit-backface-visibility:hidden;backface-visibility:hidden;border:2px solid #41403e;border-color:var(--muted-light);display:flex;flex-direction:column;position:relative;will-change:transform;word-wrap:break-word}.card:hover{transform:translate3d(0,2px,0);box-shadow:2px 8px 8px -5px rgba(0,0,0,.3)}.card .card-footer,.card .card-header{background-color:#41403e;background-color:var(--white-dark);border-color:#41403e;border-color:var(--muted-light);padding:.75rem 1.25rem}.card .card-header{border-bottom-style:solid;border-bottom-width:2px}.card .card-footer{border-top-style:solid;border-top-width:2px}.card .card-body{flex:1 1 auto;padding:1.25rem}.card .card-body .card-title,.card .card-body h4{margin-bottom:.5rem;margin-top:0}.card .card-body .card-subtitle,.card .card-body h5{color:#0b74d5;margin-bottom:.5rem;margin-top:0}.card .card-body .card-text,.card .card-body p{margin-bottom:1rem;margin-top:0}.card .card-body .card-link+.card-link,.card .card-body a+a{margin-left:1.25rem}.card .image-bottom,.card .image-top,.card img{border:0;border-radius:0}input,select,textarea{color:#41403e;color:var(--primary);background:transparent;border-bottom-left-radius:15px 255px;border-bottom-right-radius:225px 15px;border-top-left-radius:255px 15px;border-top-right-radius:15px 225px;border:2px solid #41403e;border-color:var(--primary);display:block;font-size:1rem;outline:none;padding:.5rem}input:focus,select:focus,textarea:focus{border:2px solid #41403e;border-color:var(--secondary)}select{height:2.35rem}.disabled,input.disabled,input[disabled],select.disabled,select[disabled],textarea.disabled,textarea[disabled]{cursor:not-allowed;opacity:.5}.form-group{margin-bottom:1rem}.form-group>label,.form-group legend{display:inline-block;margin-bottom:.5rem}.form-group .input-block{width:100%}.form-group textarea{max-height:90vh;max-width:100%}.form-group textarea.no-resize{resize:none}.form-group .paper-check,.form-group .paper-radio{cursor:pointer;display:block;margin-bottom:.5rem}.form-group .paper-check input,.form-group .paper-radio input{border:0;height:1px;margin:-1px;opacity:0;overflow:hidden;padding:0;position:absolute;width:1px}.form-group .paper-check input+span,.form-group .paper-radio input+span{display:block}.form-group .paper-check input+span:before,.form-group .paper-radio input+span:before{border:2px solid #41403e;border-color:var(--primary);content:"";display:inline-block;height:1rem;margin-right:.75em;position:relative;vertical-align:-.25em;width:1rem}.form-group .paper-check input[type=radio]+span:before,.form-group .paper-radio input[type=radio]+span:before{border-bottom-left-radius:.7rem 1rem;border-bottom-right-radius:1rem .9rem;border-top-left-radius:1rem 1rem;border-top-right-radius:1rem .6rem}.form-group .paper-check input[type=radio]:checked+span:before,.form-group .paper-radio input[type=radio]:checked+span:before{background:url("data:image/svg+xml;charset=utf-8,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'%3E%3Cpath fill='%230b74d5' d='M49.346 46.341c-3.79-2.005 3.698-10.294 7.984-8.89 8.713 2.852 4.352 20.922-4.901 20.269-4.684-.33-12.616-7.405-14.38-11.818-2.375-5.938 7.208-11.688 11.624-13.837 9.078-4.42 18.403-3.503 22.784 6.651 4.049 9.378 6.206 28.09-1.462 36.276-7.091 7.567-24.673 2.277-32.357-1.079-11.474-5.01-24.54-19.124-21.738-32.758 3.958-19.263 28.856-28.248 46.044-23.244 20.693 6.025 22.012 36.268 16.246 52.826-5.267 15.118-17.03 26.26-33.603 21.938-11.054-2.883-20.984-10.949-28.809-18.908C9.236 66.096 2.704 57.597 6.01 46.371c3.059-10.385 12.719-20.155 20.892-26.604C40.809 8.788 58.615 1.851 75.058 12.031c9.289 5.749 16.787 16.361 18.284 27.262.643 4.698.646 10.775-3.811 13.746'/%3E%3C/svg%3E") 0 no-repeat}.form-group .paper-check input[type=checkbox]+span:before,.form-group .paper-radio input[type=checkbox]+span:before{border-bottom-left-radius:15px 255px;border-bottom-right-radius:225px 15px;border-top-left-radius:255px 15px;border-top-right-radius:15px 225px}.form-group .paper-check input[type=checkbox]:checked+span:before,.form-group .paper-radio input[type=checkbox]:checked+span:before{background:url("data:image/svg+xml;charset=utf-8,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'%3E%3Cpath stroke='%230b74d5' stroke-width='16' d='M13 62c.61 1.6 1.304 2.304 1.757 2.757l2.076 2.076c.542.542 1.042 1.06 1.829 1.824.578.56 1.005.97 2.026 1.744.559.424 1.191.84 1.884 1.284 1.165.746 1.598 1.002 2.5 1.551.47.286 1.437.869 1.93 1.165.998.6 1.997 1.198 2.494 1.499.985.598 1.47.896 1.947 1.2 1.397.89 1.837 1.197 2.7 1.796.422.292 1.24.877 2.056 1.419a33.039 33.039 0 002.38 1.438c.744.409 1.451.758 2.378 1.226.761.383 1.55.828 2.407 1.41.731.497 1.496 1.083 2.279 1.258.355.08.147-.955.357-1.868.181-.787.982-1.214 1-2.079.02-.995.08-1.8.425-2.561.436-.96.54-1.668.797-2.682.188-.747.397-1.312.778-2.624.209-.718.415-1.486.708-2.28.155-.418.774-1.731 1.348-2.641.306-.484.65-.97 1.007-1.474.747-1.06 1.153-1.602 1.937-2.771.406-.606.803-1.235 1.205-1.877.407-.65.814-1.312 1.231-1.975.42-.668.834-1.343 1.73-2.648.448-.65.915-1.284 1.387-1.91.47-.623.947-1.236 1.422-1.846.94-1.21 1.861-2.409 2.303-3.01a84.919 84.919 0 002.46-3.543c1.106-1.685 1.441-2.236 1.777-2.771.328-.525.963-1.546 1.274-2.04a89.78 89.78 0 011.51-2.325c.591-.864 1.18-1.68 1.465-2.075.55-.761 1.317-1.823 1.779-2.49.439-.634.853-1.252 1.457-2.157.596-.891.965-1.468 1.515-2.23.584-.809 1.125-1.402 1.838-2.123.613-.62.451-1.483.704-2.347.257-.878.755-1.625 1-2.41.251-.803.763-1.394 1.332-2.254.546-.824.735-1.671 1.316-2.336.556-.636 1.386-1.226 1.859-1.9.508-.724.789-1.4 1.603-1.567l.712-.49' fill='none'/%3E%3C/svg%3E") 0 no-repeat}.form-group .paper-switch-2-label,.form-group .paper-switch-label{cursor:pointer;float:left}.form-group .paper-switch-label{margin:-6px 10px 0 0}.form-group .paper-switch-2-label{margin:0 10px 0 0}.form-group .paper-switch,.form-group .paper-switch-2{display:block;float:left;margin:0 10px 0 0;position:relative}.form-group .paper-switch-2 input,.form-group .paper-switch input{height:0;opacity:0;width:0}.form-group .paper-switch-2 input:checked+.paper-switch-slider,.form-group .paper-switch input:checked+.paper-switch-slider{background-color:#41403e;background-color:var(--success-light)}.form-group .paper-switch-2 input:checked+.paper-switch-slider:before,.form-group .paper-switch input:checked+.paper-switch-slider:before{transform:translateX(26px)}.form-group .paper-switch-2 input:focus+.paper-switch-slider,.form-group .paper-switch input:focus+.paper-switch-slider{box-shadow:0 0 3px #0b74d5}.form-group .paper-switch-2 .paper-switch-slider,.form-group .paper-switch .paper-switch-slider{border-bottom-left-radius:15px 255px;border-bottom-right-radius:225px 15px;border-top-left-radius:255px 15px;border-top-right-radius:15px 225px;border:2px solid #41403e;border-color:var(--primary);bottom:0;cursor:pointer;left:0;position:absolute;right:0;top:0;transition:.4s}.form-group .paper-switch-2 .paper-switch-slider:before,.form-group .paper-switch .paper-switch-slider:before{background:#41403e;background:var(--secondary);border-bottom-left-radius:15px 255px;border-bottom-right-radius:225px 15px;border-top-left-radius:255px 15px;border-top-right-radius:15px 225px;content:"";left:4px;position:absolute;transition:.4s}.form-group .paper-switch-2 .paper-switch-slider.round,.form-group .paper-switch .paper-switch-slider.round{border-bottom-left-radius:.7rem 1rem;border-bottom-right-radius:1rem .9rem;border-top-left-radius:1rem 1rem;border-top-right-radius:1rem .6rem;border:2px solid #41403e;border-color:var(--primary)}.form-group .paper-switch-2 .paper-switch-slider.round:before,.form-group .paper-switch .paper-switch-slider.round:before{background:url("data:image/svg+xml;charset=utf-8,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'%3E%3Cpath fill='%230071de' d='M49.346 46.341c-3.79-2.005 3.698-10.294 7.984-8.89 8.713 2.852 4.352 20.922-4.901 20.269-4.684-.33-12.616-7.405-14.38-11.818-2.375-5.938 7.208-11.688 11.624-13.837 9.078-4.42 18.403-3.503 22.784 6.651 4.049 9.378 6.206 28.09-1.462 36.276-7.091 7.567-24.673 2.277-32.357-1.079-11.474-5.01-24.54-19.124-21.738-32.758 3.958-19.263 28.856-28.248 46.044-23.244 20.693 6.025 22.012 36.268 16.246 52.826-5.267 15.118-17.03 26.26-33.603 21.938-11.054-2.883-20.984-10.949-28.809-18.908C9.236 66.096 2.704 57.597 6.01 46.371c3.059-10.385 12.719-20.155 20.892-26.604C40.809 8.788 58.615 1.851 75.058 12.031c9.289 5.749 16.787 16.361 18.284 27.262.643 4.698.646 10.775-3.811 13.746'/%3E%3C/svg%3E") 0 no-repeat;border-bottom-left-radius:.7rem 1rem;border-bottom-right-radius:1rem .9rem;border-top-left-radius:1rem 1rem;border-top-right-radius:1rem .6rem;left:4px}.form-group .paper-switch{height:12px;width:60px}.form-group .paper-switch .paper-switch-slider:before{bottom:-6px;height:20px;width:20px}.form-group .paper-switch .paper-switch-slider.round:before{bottom:-7px;height:23px;width:23px}.form-group .paper-switch-2{height:22px;width:50px}.form-group .paper-switch-2 .paper-switch-slider.round:before,.form-group .paper-switch-2 .paper-switch-slider:before{bottom:2px;height:14px;width:14px}.form-group .paper-switch-tile{cursor:pointer;display:block;float:left;height:80px;margin:40px 0 0 40px;perspective:1000px;position:relative;transform:translate(-50%,-50%);transform-style:preserve-3d;width:80px}.form-group .paper-switch-tile:hover .paper-switch-tile-card{box-shadow:2px 8px 4px -5px rgba(0,0,0,.2);transform:rotateX(30deg)}.form-group .paper-switch-tile:hover:checked+.paper-switch-tile-card{background-color:transparent;box-shadow:0 10px 15px -15px rgba(0,0,0,.9);transform:rotateX(150deg)}.form-group .paper-switch-tile input{display:none}.form-group .paper-switch-tile input:checked+.paper-switch-tile-card{transform:rotateX(180deg)}.form-group .paper-switch-tile-card{background-color:transparent;border-color:transparent;height:100%;position:relative;transform-style:preserve-3d;transition:all .6s;width:100%}.form-group .paper-switch-tile-card div{-webkit-backface-visibility:hidden;backface-visibility:hidden;box-shadow:2px 8px 8px -5px rgba(0,0,0,.3);height:100%;line-height:70px;position:absolute;text-align:center;width:100%}.form-group .paper-switch-tile-card .paper-switch-tile-card-back{transform:rotateX(180deg)}.form-group input[type=range]{-webkit-appearance:none;-moz-appearance:none;appearance:none;border-width:0;padding:0}.form-group input[type=range]::-webkit-slider-runnable-track{background:#41403e;background:var(--secondary);border-radius:18px;border:1px solid #41403e;border-color:var(--primary);box-shadow:1px 1px 1px #000,0 0 1px #0d0d0d;cursor:pointer;height:8px;margin:10px 0;width:100%}.form-group input[type=range]::-webkit-slider-thumb{background:#41403e;background:var(--white);-webkit-appearance:none;appearance:none;border-bottom-left-radius:.7rem 1rem;border-bottom-right-radius:1rem .9rem;border-top-left-radius:1rem 1rem;border-top-right-radius:1rem .6rem;border:1px solid #41403e;border-color:var(--primary);box-shadow:1px 1px 1px #000,0 0 1px #0d0d0d;cursor:pointer;height:36px;margin-top:-14px;width:16px}.form-group input[type=range]::-moz-range-track{background:#41403e;background:var(--secondary);border-color:#41403e;border-color:var(--primary);border-radius:18px;box-shadow:1px 1px 1px #000,0 0 1px #0d0d0d;cursor:pointer;height:8px;width:100%}.form-group input[type=range]::-moz-range-thumb{background:#41403e;background:var(--white);border-bottom-left-radius:.7rem 1rem;border-bottom-right-radius:1rem .9rem;border-top-left-radius:1rem 1rem;border-top-right-radius:1rem .6rem;border:1px solid #41403e;border-color:var(--primary);box-shadow:1px 1px 1px #000,0 0 1px #0d0d0d;cursor:pointer;height:36px;width:16px}.form-group input[type=range]::-ms-track{background:transparent;border-color:transparent;border-width:16px 0;color:transparent;cursor:pointer;height:8px;width:100%}.form-group input[type=range]::-ms-fill-lower,.form-group input[type=range]::-ms-fill-upper{background:#41403e;background:var(--secondary);border-radius:18px;border:1px solid #41403e;border-color:var(--primary);box-shadow:1px 1px 1px #000,0 0 1px #0d0d0d}.form-group input[type=range]::-ms-thumb{background:#41403e;background:var(--white);border-bottom-left-radius:.7rem 1rem;border-bottom-right-radius:1rem .9rem;border-top-left-radius:1rem 1rem;border-top-right-radius:1rem .6rem;border:1px solid #41403e;box-shadow:1px 1px 1px #000,0 0 1px #0d0d0d;cursor:pointer;height:36px;width:16px}fieldset.form-group{border:0;padding:0}.modal{transition:opacity 235ms ease-in-out 0s;background:rgba(0,0,0,.6);flex:1 1 auto;opacity:0;position:fixed;text-align:left;visibility:hidden;word-wrap:break-word;z-index:200}.modal,.modal-bg{bottom:0;left:0;right:0;top:0}.modal-bg{cursor:pointer;position:absolute}.modal .modal-body{color:#41403e;color:var(--primary);background:#41403e;background:var(--main-background);transition:all 235ms ease-in-out 0s;-webkit-backface-visibility:hidden;backface-visibility:hidden;border:2px solid;left:50%;padding:1.25rem;position:absolute;top:0;transform:translate(-50%,-50%)}@media only screen and (max-width:768px){.modal .modal-body{box-sizing:border-box;width:90%}}.modal .btn-close{color:#41403e;color:var(--primary-light);transition:all 235ms ease-in-out 0s;cursor:pointer;font-size:30px;height:1.1rem;position:absolute;right:1rem;text-decoration:none;top:1rem;width:1.1rem}.modal .btn-close:active,.modal .btn-close:focus,.modal .btn-close:hover{color:#41403e;color:var(--primary)}.modal .modal-title,.modal h4{margin-bottom:.5rem;margin-top:0}.modal .modal-subtitle,.modal h5{color:#41403e;color:var(--secondary);margin-bottom:.5rem;margin-top:0}.modal .modal-text,.modal p{margin-bottom:1rem;margin-top:0}.modal .modal-link+.modal-link,.modal a+a{margin-left:1.25rem}.modal .paper-btn{background:#41403e;background:var(--main-background);display:inline-block;text-decoration:none}.modal .modal-link,.modal a{background-image:linear-gradient(5deg,transparent 65%,#0b74d5 80%,transparent 90%),linear-gradient(165deg,transparent 5%,#0b74d5 15%,transparent 25%),linear-gradient(165deg,transparent 45%,#0b74d5 55%,transparent 65%),linear-gradient(15deg,transparent 25%,#0b74d5 35%,transparent 50%);background-position:0 90%;background-repeat:repeat-x;background-size:4px 3px;cursor:pointer;text-decoration:none}.modal .modal-link:focus,.modal .modal-link:hover,.modal .modal-link:visited,.modal a:focus,.modal a:hover,.modal a:visited{color:#41403e;color:var(--primary);text-decoration:none}.modal-state{display:none}.modal-state:checked+.modal{opacity:1;visibility:visible}.modal-state:checked+.modal .modal-body{top:50%}[popover-bottom],[popover-left],[popover-right],[popover-top]{margin:24px;position:relative}[popover-bottom]:hover:after,[popover-left]:hover:after,[popover-right]:hover:after,[popover-top]:hover:after{opacity:1;transition:opacity 235ms ease-in-out,visibility 0s linear;visibility:visible}[popover-bottom]:after,[popover-left]:after,[popover-right]:after,[popover-top]:after{border-bottom-left-radius:15px 255px;border-bottom-right-radius:225px 15px;border-top-left-radius:255px 15px;border-top-right-radius:15px 225px;background-color:#41403e;background-color:var(--light-dark);color:#41403e;color:var(--primary-inverse);border:2px solid #41403e;border-color:var(--light-dark);font-size:.7em;left:50%;min-width:80px;opacity:0;padding:4px 2px;position:absolute;text-align:center;top:-6px;transform:translateX(-50%) translateY(-100%);transition:opacity 235ms ease-in-out,visibility 0s linear 235ms;visibility:hidden}[popover-left]:before{left:0;margin-left:-12px;top:50%;transform:translateY(-50%) rotate(-90deg)}[popover-left]:after{content:attr(popover-left);left:0;margin-left:-8px;top:50%;transform:translateX(-100%) translateY(-50%)}[popover-right]:before{left:100%;margin-left:1px;top:50%;transform:translatey(-50%) rotate(90deg)}[popover-right]:after{content:attr(popover-right);left:100%;margin-left:8px;top:50%;transform:translateX(0) translateY(-50%)}[popover-top]:before{left:50%}[popover-top]:after{content:attr(popover-top);left:50%}[popover-bottom]:before{margin-top:8px;top:100%;transform:translateX(-50%) translatey(-100%) rotate(-180deg)}[popover-bottom]:after{content:attr(popover-bottom);margin-top:8px;top:100%;transform:translateX(-50%) translateY(0)}.progress{border-bottom-left-radius:20px 115px;border-bottom-right-radius:15px 105px;border-top-left-radius:250px 15px;border-top-right-radius:25px 80px;border:2px solid;box-shadow:2px 8px 8px -5px rgba(0,0,0,.3);height:1.2rem;overflow:hidden;width:100%}.progress .bar{border-bottom-left-radius:20px 115px;border-bottom-right-radius:15px 105px;border-top-left-radius:250px 15px;border-top-right-radius:25px 80px;transition:all 235ms ease-in-out 0s;background-color:#41403e;background-color:var(--primary-light);border-color:#41403e;border-color:var(--primary);border-right:2px solid;display:flex;flex-direction:column;font-size:.6rem;height:100%;justify-content:center;text-align:center;width:0}.progress .bar.striped{background:repeating-linear-gradient(45deg,#cdcccb,#cdcccb .25rem,#b4b3b0 0,#b4b3b0 .5rem)}.progress .bar.primary{background-color:#41403e;background-color:var(--primary-light)}.progress .bar.primary.striped{background:repeating-linear-gradient(45deg,#cdcccb,#cdcccb .25rem,#b4b3b0 0,#b4b3b0 .5rem)}.progress .bar.secondary{background-color:#41403e;background-color:var(--secondary-light)}.progress .bar.secondary.striped{background:repeating-linear-gradient(45deg,#d8ebfd,#d8ebfd .25rem,#a7d3fa 0,#a7d3fa .5rem)}.progress .bar.success{background-color:#41403e;background-color:var(--success-light)}.progress .bar.success.striped{background:repeating-linear-gradient(45deg,#d5dfc8,#d5dfc8 .25rem,#bccca8 0,#bccca8 .5rem)}.progress .bar.warning{background-color:#41403e;background-color:var(--warning-light)}.progress .bar.warning.striped{background:repeating-linear-gradient(45deg,#f5f0c6,#f5f0c6 .25rem,#ede49b 0,#ede49b .5rem)}.progress .bar.danger{background-color:#41403e;background-color:var(--danger-light)}.progress .bar.danger.striped{background:repeating-linear-gradient(45deg,#f0cbc9,#f0cbc9 .25rem,#e6a5a1 0,#e6a5a1 .5rem)}.progress .bar.muted{background-color:#41403e;background-color:var(--muted-light)}.progress .bar.muted.striped{background:repeating-linear-gradient(45deg,#e6e7e9,#e6e7e9 .25rem,#caced1 0,#caced1 .5rem)}.progress .bar.w-0{width:0}.progress .bar.w-1{width:1%}.progress .bar.w-2{width:2%}.progress .bar.w-3{width:3%}.progress .bar.w-4{width:4%}.progress .bar.w-5{width:5%}.progress .bar.w-6{width:6%}.progress .bar.w-7{width:7%}.progress .bar.w-8{width:8%}.progress .bar.w-9{width:9%}.progress .bar.w-10{width:10%}.progress .bar.w-11{width:11%}.progress .bar.w-12{width:12%}.progress .bar.w-13{width:13%}.progress .bar.w-14{width:14%}.progress .bar.w-15{width:15%}.progress .bar.w-16{width:16%}.progress .bar.w-17{width:17%}.progress .bar.w-18{width:18%}.progress .bar.w-19{width:19%}.progress .bar.w-20{width:20%}.progress .bar.w-21{width:21%}.progress .bar.w-22{width:22%}.progress .bar.w-23{width:23%}.progress .bar.w-24{width:24%}.progress .bar.w-25{width:25%}.progress .bar.w-26{width:26%}.progress .bar.w-27{width:27%}.progress .bar.w-28{width:28%}.progress .bar.w-29{width:29%}.progress .bar.w-30{width:30%}.progress .bar.w-31{width:31%}.progress .bar.w-32{width:32%}.progress .bar.w-33{width:33%}.progress .bar.w-34{width:34%}.progress .bar.w-35{width:35%}.progress .bar.w-36{width:36%}.progress .bar.w-37{width:37%}.progress .bar.w-38{width:38%}.progress .bar.w-39{width:39%}.progress .bar.w-40{width:40%}.progress .bar.w-41{width:41%}.progress .bar.w-42{width:42%}.progress .bar.w-43{width:43%}.progress .bar.w-44{width:44%}.progress .bar.w-45{width:45%}.progress .bar.w-46{width:46%}.progress .bar.w-47{width:47%}.progress .bar.w-48{width:48%}.progress .bar.w-49{width:49%}.progress .bar.w-50{width:50%}.progress .bar.w-51{width:51%}.progress .bar.w-52{width:52%}.progress .bar.w-53{width:53%}.progress .bar.w-54{width:54%}.progress .bar.w-55{width:55%}.progress .bar.w-56{width:56%}.progress .bar.w-57{width:57%}.progress .bar.w-58{width:58%}.progress .bar.w-59{width:59%}.progress .bar.w-60{width:60%}.progress .bar.w-61{width:61%}.progress .bar.w-62{width:62%}.progress .bar.w-63{width:63%}.progress .bar.w-64{width:64%}.progress .bar.w-65{width:65%}.progress .bar.w-66{width:66%}.progress .bar.w-67{width:67%}.progress .bar.w-68{width:68%}.progress .bar.w-69{width:69%}.progress .bar.w-70{width:70%}.progress .bar.w-71{width:71%}.progress .bar.w-72{width:72%}.progress .bar.w-73{width:73%}.progress .bar.w-74{width:74%}.progress .bar.w-75{width:75%}.progress .bar.w-76{width:76%}.progress .bar.w-77{width:77%}.progress .bar.w-78{width:78%}.progress .bar.w-79{width:79%}.progress .bar.w-80{width:80%}.progress .bar.w-81{width:81%}.progress .bar.w-82{width:82%}.progress .bar.w-83{width:83%}.progress .bar.w-84{width:84%}.progress .bar.w-85{width:85%}.progress .bar.w-86{width:86%}.progress .bar.w-87{width:87%}.progress .bar.w-88{width:88%}.progress .bar.w-89{width:89%}.progress .bar.w-90{width:90%}.progress .bar.w-91{width:91%}.progress .bar.w-92{width:92%}.progress .bar.w-93{width:93%}.progress .bar.w-94{width:94%}.progress .bar.w-95{width:95%}.progress .bar.w-96{width:96%}.progress .bar.w-97{width:97%}.progress .bar.w-98{width:98%}.progress .bar.w-99{width:99%}.progress .bar.w-100{width:100%}.progress .bar.w-0,.progress .bar.w-100{border-right:0}.tabs .content{display:none;flex-basis:100%;padding:.75rem 0 0}.tabs input{display:none}.tabs input:checked+label{color:#41403e;color:var(--primary);border-bottom:3px solid #41403e;border-bottom-color:var(--secondary)}.tabs input[id$=tab1]:checked~div[id$=content1],.tabs input[id$=tab2]:checked~div[id$=content2],.tabs input[id$=tab3]:checked~div[id$=content3],.tabs input[id$=tab4]:checked~div[id$=content4],.tabs input[id$=tab5]:checked~div[id$=content5]{display:block}.tabs label{color:#41403e;color:var(--primary-light);display:inline-block;font-weight:600;margin:0 0 -1px;padding:.75rem;text-align:center}.tabs label:hover{color:#41403e;color:var(--muted);cursor:pointer}.margin{margin:1rem}.margin-top{margin-top:1rem}.margin-top-large{margin-top:2rem}.margin-top-small{margin-top:.5rem}.margin-top-none{margin-top:0}.margin-right{margin-right:1rem}.margin-right-large{margin-right:2rem}.margin-right-small{margin-right:.5rem}.margin-right-none{margin-right:0}.margin-bottom{margin-bottom:1rem}.margin-bottom-large{margin-bottom:2rem}.margin-bottom-small{margin-bottom:.5rem}.margin-bottom-none{margin-bottom:0}.margin-left{margin-left:1rem}.margin-left-large{margin-left:2rem}.margin-left-small{margin-left:.5rem}.margin-left-none{margin-left:0}.margin-large{margin:2rem}.margin-small{margin:.5rem}.margin-none{margin:0}.padding{padding:1rem}.padding-top{padding-top:1rem}.padding-top-large{padding-top:2rem}.padding-top-small{padding-top:.5rem}.padding-top-none{padding-top:0}.padding-right{padding-right:1rem}.padding-right-large{padding-right:2rem}.padding-right-small{padding-right:.5rem}.padding-right-none{padding-right:0}.padding-bottom{padding-bottom:1rem}.padding-bottom-large{padding-bottom:2rem}.padding-bottom-small{padding-bottom:.5rem}.padding-bottom-none{padding-bottom:0}.padding-left{padding-left:1rem}.padding-left-large{padding-left:2rem}.padding-left-small{padding-left:.5rem}.padding-left-none{padding-left:0}.padding-large{padding:2rem}.padding-small{padding:.5rem}.padding-none{padding:0}nav{background-color:#41403e;background-color:var(--main-background);display:flex;padding:.3rem;position:relative;width:100%;z-index:100}@media only screen and (max-width:768px){nav{display:block}}nav .bar1,nav .bar2,nav .bar3{background-color:#41403e;background-color:var(--primary);border-color:#41403e;color:#41403e;color:var(--primary);border-bottom-left-radius:15px 5px;border-bottom-right-radius:15px 3px;border-bottom:5px solid;border-color:var(--primary);margin:6px 0;transition:.4s;width:2rem}nav .collapsible input[id^=collapsible]:checked+button .bar1,nav .collapsible input[id^=collapsible]:checked+label .bar1{transform:rotate(-45deg) translate(-9px,7px)}nav .collapsible input[id^=collapsible]:checked+button .bar2,nav .collapsible input[id^=collapsible]:checked+label .bar2{opacity:0}nav .collapsible input[id^=collapsible]:checked+button .bar3,nav .collapsible input[id^=collapsible]:checked+label .bar3{transform:rotate(45deg) translate(-8px,-9px)}nav.split-nav{justify-content:space-between}nav.fixed{left:0;position:fixed;right:0;top:0}nav div{margin:0 1rem}nav ul.inline{margin-bottom:0;margin-top:10px;padding:0}nav ul.inline li{display:inline-block;margin:0 .5rem}@media only screen and (max-width:768px){nav ul.inline li{display:block;margin:1rem 0}}nav a{color:#41403e;color:var(--primary);background-image:none;border-bottom-left-radius:15px 3px;border-bottom-right-radius:15px 5px;border-bottom:5px solid #41403e;border-bottom-color:var(--primary);padding-bottom:.1rem}nav a:hover{border-color:#41403e;border-bottom:5px solid;border-color:var(--primary-light)}nav ul.inline li a{font-size:1.3rem}nav ul.inline li:before{content:""}@media only screen and (max-width:992px){nav ul{text-align:center}}nav .nav-brand h1,nav .nav-brand h2,nav .nav-brand h3,nav .nav-brand h4,nav .nav-brand h5,nav .nav-brand h6{margin:0 0 .2rem}@media only screen and (max-width:768px){nav .collapsible{width:100%}}nav .collapsible input[id^=collapsible]:checked~div.collapsible-body{margin:0;max-height:960px;opacity:1;padding:0}nav .collapsible .collapsible-body,nav .collapsible:first-of-type{border:0}@media only screen and (min-width:769px){nav .collapsible .collapsible-body,nav .collapsible:first-of-type{display:contents}}nav div.collapsible-body{padding:none}nav .collapsible label{border-bottom-left-radius:15px 255px;border-bottom-right-radius:225px 15px;border-top-left-radius:255px 15px;border-top-right-radius:15px 225px;border:2px solid #41403e;border-color:var(--primary)}nav .collapsible>button{border:0}nav .collapsible>button,nav .collapsible>label{background-color:#41403e;background-color:var(--main-background);display:none;font-size:.5rem;margin-right:1rem;padding:.25rem;position:absolute;right:0;top:.2rem}@media only screen and (max-width:768px){nav .collapsible>button,nav .collapsible>label{display:block}}"""

UA_PC = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
         "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36")

ALLOWED = ["内容质量", "剪辑制作", "价格付费", "态度互动", "广告推广", "其他"]

ASPECT_KEYWORDS = {
    "内容质量": ["内容", "选题", "干货", "信息量", "深度", "观点", "逻辑", "价值", "有用", "水", "蹭热点", "编"],
    "剪辑制作": ["剪辑", "节奏", "卡顿", "画质", "音质", "配音", "字幕", "糊", "拖沓", "转场", "BGM", "吵", "晃"],
    "价格付费": ["价格", "贵", "便宜", "收费", "付费", "会员", "性价比", "退钱", "割韭菜", "值"],
    "态度互动": ["态度", "回复", "互动", "语气", "敷衍", "傲慢", "真诚", "宠粉", "不理", "高冷", "暖心"],
    "广告推广": ["广告", "推广", "恰饭", "带货", "链接", "商单", "植入"],
}
POS = ["好", "棒", "赞", "喜欢", "支持", "优秀", "清晰", "有用", "干货", "值得", "真实", "满意",
       "厉害", "牛", "绝了", "爱了", "舒服", "专业", "良心", "学到", "感谢", "不错", "给力",
       "暖心", "真诚", "宠粉", "便宜", "性价比", "值", "好看", "好听"]
NEG = ["差", "烂", "垃圾", "无语", "失望", "敷衍", "贵", "卡", "糊", "拖", "傲慢", "恶心",
       "反感", "劝退", "退钱", "吐槽", "难听", "水", "割韭菜", "蹭热点", "不行", "拉胯",
       "烦", "吵", "假", "骗", "高冷", "广告", "恰饭"]
NEGATION = ["不", "没", "无", "别", "未", "非"]

SAMPLE = [
    "这期选题太好了，信息量很大，学到了很多，支持up主！",
    "内容干货满满，逻辑清晰，讲得比很多付费课都好。",
    "选题有点跟风蹭热点，内容水，没什么意思。",
    "整体不错，就是剪辑节奏有点拖沓，中间好长一段没信息。",
    "剪辑太碎了，转场晃得我头晕，能不能稳一点。",
    "画质和音质都很清晰，字幕也专业，看得舒服。",
    "配音有点出戏，建议换个声音或者自己配。",
    "这期节奏很好，废话少，干货多，爱了。",
    "付费内容值不值？我觉得挺值的，讲得细。",
    "价格太贵了，一个会员收这么多，割韭菜吧。",
    "收费可以理解，但希望能便宜点，学生党压力大。",
    "性价比一般，免费部分比付费部分还好。",
    "up主回复很真诚，问的问题都耐心答了，宠粉。",
    "私信不回，评论区也不理人，态度有点高冷。",
    "客服态度敷衍，问半天就回一句，很失望。",
    "互动做得不错，每条评论都尽量回，暖心。",
    "这期太棒了，观点很独特，值得反复看。",
    "内容深度不够，感觉是拼凑的，有点失望。",
    "选题很贴近生活，讲出了我们的心声，赞。",
    "剪辑越来越专业了，进步很大，支持！",
    "音质有点糊，戴耳机听很难受。",
    "价格能接受，内容质量对得起这个价。",
    "退钱！付费之后内容明显缩水，无语。",
    "up主态度很好，出了问题马上道歉并改进。",
    "这期有点水，感觉在凑时长。",
    "观点有逻辑，案例也真实，学到了。",
    "节奏拖沓，看了一半就关了。",
    "会员价格还行，就是更新太慢。",
    "评论区氛围很好，up主也经常互动。",
    "内容不错，但广告有点多，稍微影响体验。",
    "剪辑能不能别老用那种吓人的音效，烦。",
    "选题很棒，希望多出这类深度内容。",
    "讲得太浅了，都是常识，没什么新东西。",
    "画质提升了，看着很舒服，专业。",
    "收费没问题，但希望有试看。",
    "态度傲慢，提意见就被怼，取关了。",
    "这期干货真的多，做了笔记，感谢！",
    "内容有点假，感觉在编故事。",
    "节奏可以的，就是字幕有几处错别字。",
    "up主很真诚，会看评论，支持到底。",
    "价格偏贵，同类内容有更便宜的。",
    "剪辑节奏舒服，BGM也选得好。",
    "选题一般，没什么新意。",
    "这期广告太硬了，恰饭能不能自然点。",
    "整体质量很高，值得推荐给朋友。",
]


HOT_DEMO_TRENDING = [
    ("B站为BLG加油", 52363378), ("WB战胜JDG", 48363700),
    ("UP主应援BLG", 38817503), ("KPL总决赛", 25607570),
    ("周杰伦新歌", 4966082), ("AI换脸新规", 3482828),
    ("国风舞台", 2867183), ("毕业季", 2110154),
    ("夏日歌单", 1989553), ("独立游戏", 1693512),
]

HOT_DEMO_VIDEOS = [
    ("全网都在循环的现场版，耳机党狂喜", "音乐现场研究所", 3280000, 286000, 18400, 9200, 3, "04:18", "BV1DEMO00001"),
    ("我把评论区的高赞故事拍成了短片", "故事放映厅", 1860000, 173000, 9600, 5100, 8, "08:42", "BV1DEMO00002"),
    ("三分钟看懂这次热点为什么出圈", "热点观察局", 1420000, 98000, 7300, 6800, 1, "03:07", "BV1DEMO00003"),
    ("路人视角：现场到底发生了什么", "城市漫游者", 980000, 76000, 4200, 3900, 5, "06:25", "BV1DEMO00004"),
    ("粉丝二创混剪，氛围感拉满", "剪辑实验室", 760000, 92000, 3800, 2700, 11, "02:36", "BV1DEMO00005"),
    ("数据复盘：热度是怎么一步步起来的", "数据不冰冷", 540000, 51000, 2100, 3400, 2, "07:12", "BV1DEMO00006"),
    ("当事UP主回应：先把事情说清楚", "认真说话", 430000, 67000, 3900, 5900, 4, "05:44", "BV1DEMO00007"),
    ("一分钟看完本周最热名场面", "每周名场面", 360000, 28000, 1600, 2100, 14, "01:08", "BV1DEMO00008"),
]


def now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def normalize(text):
    text = re.sub(r"<[^>]+>", " ", str(text or ""))
    text = html.unescape(text)
    text = text.replace("\u200b", "").replace("\xa0", " ")
    text = re.sub(r"\s+", " ", text).strip()
    return text


_OC_CFG = {"loaded": False, "key": "", "base": "", "model": ""}


def load_opencode_llm():
    if _OC_CFG["loaded"]:
        return _OC_CFG
    _OC_CFG["loaded"] = True
    try:
        p = os.path.join(os.path.expanduser("~"), ".config", "opencode", "opencode.json")
        data = json.load(open(p, encoding="utf-8"))
        provs = data.get("provider") or {}
        for name in ["cuc-copy", "cuc"]:
            pv = provs.get(name)
            if not pv:
                continue
            opts = pv.get("options") or {}
            key = opts.get("apiKey", "")
            bu = opts.get("baseURL", "")
            base = (bu.rstrip("/") + "/chat/completions") if bu else ""
            models = list((pv.get("models") or {}).keys())
            if key and base:
                _OC_CFG.update({"key": key, "base": base, "model": models[0] if models else ""})
                break
    except Exception:
        pass
    return _OC_CFG


_LOCAL_CFG = {"loaded": False, "key": "", "base": "", "model": ""}


def load_local_config():
    if _LOCAL_CFG["loaded"]:
        return _LOCAL_CFG
    _LOCAL_CFG["loaded"] = True
    try:
        p = os.path.join(DATA_DIR, "config.json")
        if os.path.exists(p):
            d = json.load(open(p, encoding="utf-8"))
            for k in ["key", "base", "model"]:
                if d.get(k):
                    _LOCAL_CFG[k] = str(d.get(k))
    except Exception:
        pass
    return _LOCAL_CFG


def llm_key(cfg):
    return ((cfg or {}).get("key") or os.environ.get("DEEPSEEK_API_KEY", "")
            or load_opencode_llm()["key"] or load_local_config()["key"])


def bili_headers(cookie):
    return {
        "User-Agent": UA_PC,
        "Referer": "https://www.bilibili.com/",
        "Accept": "application/json, text/plain, */*",
        "Cookie": cookie or "",
    }


def http_get(url, headers=None, timeout=15):
    req = urllib.request.Request(url, headers=headers or {"User-Agent": UA_PC})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "ignore")


def http_post_json(url, payload, headers, timeout=90):
    req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"),
                                 headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8", "ignore"))


# ---------------- B站 WBI 签名 ----------------
MIXIN_KEY_ENC_TAB = [
    46, 47, 18, 2, 53, 8, 23, 32, 15, 50, 10, 31, 58, 3, 45, 35, 27, 43, 5, 49,
    33, 9, 42, 19, 29, 28, 14, 39, 12, 38, 41, 13, 37, 48, 7, 16, 24, 55, 40,
    61, 26, 17, 0, 1, 60, 51, 30, 4, 22, 25, 54, 21, 56, 59, 6, 63, 57, 62, 11,
    36, 20, 34, 44, 52,
]


def ensure_buvid(cookie):
    if "buvid3=" in (cookie or ""):
        return cookie
    try:
        d = json.loads(http_get("https://api.bilibili.com/x/frontend/finger/spi",
                                bili_headers(cookie)))
        b3 = (d.get("data") or {}).get("b_3", "")
        b4 = (d.get("data") or {}).get("b_4", "")
        add = []
        if b3:
            add.append("buvid3=" + b3)
        if b4:
            add.append("buvid4=" + b4)
        if add:
            return (cookie + ("; " if cookie else "") + "; ".join(add))
    except Exception:
        pass
    return cookie or ""


def get_mixin_key(cookie):
    nav = json.loads(http_get("https://api.bilibili.com/x/web-interface/nav",
                              bili_headers(cookie)))
    wbi = (nav.get("data") or {}).get("wbi_img") or {}
    img = (wbi.get("img_url") or "").rsplit("/", 1)[-1].split(".")[0]
    sub = (wbi.get("sub_url") or "").rsplit("/", 1)[-1].split(".")[0]
    raw = img + sub
    if len(raw) < 64:
        raise RuntimeError("获取 B站 WBI key 失败，请检查 Cookie 或网络")
    return "".join(raw[i] for i in MIXIN_KEY_ENC_TAB)[:32]


def sign_wbi(params, mixin_key):
    params = dict(params)
    params["wts"] = int(time.time())
    clean = {}
    for k, v in params.items():
        clean[k] = "".join(ch for ch in str(v) if ch not in "!'()*")
    query = urllib.parse.urlencode(sorted(clean.items()), quote_via=urllib.parse.quote)
    clean["w_rid"] = hashlib.md5((query + mixin_key).encode("utf-8")).hexdigest()
    return clean


WBI_CACHE = {"key": "", "ts": 0.0}
HOT_WORDS_CACHE = {"ts": 0.0, "limit": 0, "items": []}


def cached_mixin_key(cookie):
    if WBI_CACHE["key"] and time.time() - WBI_CACHE["ts"] < 600:
        return WBI_CACHE["key"]
    key = get_mixin_key(cookie)
    WBI_CACHE["key"], WBI_CACHE["ts"] = key, time.time()
    return key


def fmt_num(n):
    try:
        n = int(n or 0)
    except Exception:
        return "0"
    if n >= 100000000:
        return "%.1f亿" % (n / 100000000.0)
    if n >= 10000:
        return "%.1f万" % (n / 10000.0)
    return str(n)


def parse_day(value):
    value = (value or "").strip()
    if not value:
        return None
    try:
        return datetime.strptime(value, "%Y-%m-%d")
    except Exception:
        return None


def heat_score(video):
    play = max(0, int(video.get("play") or 0))
    like = max(0, int(video.get("like") or 0))
    danmaku = max(0, int(video.get("danmaku") or 0))
    review = max(0, int(video.get("review") or 0))
    raw = (0.45 * math.log10(play + 1) + 0.30 * math.log10(like + 1)
           + 0.15 * math.log10(danmaku + 1) + 0.10 * math.log10(review + 1))
    score = int(round(min(100.0, max(1.0, raw / 8.0 * 100))))
    try:
        age_days = max(0, (time.time() - int(video.get("pubdate") or 0)) / 86400.0)
        if age_days <= 3:
            score += 5
        elif age_days <= 14:
            score += 3
        elif age_days <= 30:
            score += 1
    except Exception:
        pass
    return min(100, score)


def heat_level(score):
    if score >= 80:
        return "爆"
    if score >= 65:
        return "热"
    if score >= 50:
        return "温"
    return "新"


def _clean_title(text):
    return normalize(re.sub(r"<[^>]+>", "", str(text or "")))


def _normalize_search_video(r):
    bvid = str(r.get("bvid") or "").strip()
    pub = int(r.get("pubdate") or 0)
    pic = str(r.get("pic") or "")
    if pic.startswith("//"):
        pic = "https:" + pic
    v = {
        "bvid": bvid,
        "title": _clean_title(r.get("title") or ""),
        "author": normalize(r.get("author") or ""),
        "play": int(r.get("play") or 0),
        "like": int(r.get("like") or 0),
        "danmaku": int(r.get("danmaku") or 0),
        "review": int(r.get("review") or 0),
        "favorites": int(r.get("favorites") or 0),
        "pubdate": pub,
        "pub_date": datetime.fromtimestamp(pub).strftime("%Y-%m-%d") if pub else "",
        "duration": str(r.get("duration") or ""),
        "pic": pic,
        "description": normalize(r.get("description") or ""),
        "url": "https://www.bilibili.com/video/" + bvid if bvid else "",
    }
    v["heat"] = heat_score(v)
    v["heat_level"] = heat_level(v["heat"])
    return v


def _hot_result(keyword, videos, source, begin="", end="", notice=""):
    videos = sorted(videos, key=lambda x: (-int(x.get("heat") or 0),
                                           -int(x.get("play") or 0)))
    authors = {}
    timeline = {}
    for v in videos:
        a = v.get("author") or "未知UP主"
        d = authors.setdefault(a, {"author": a, "count": 0, "play": 0, "heat": 0})
        d["count"] += 1
        d["play"] += int(v.get("play") or 0)
        d["heat"] += int(v.get("heat") or 0)
        day = v.get("pub_date") or "未知日期"
        timeline.setdefault(day, []).append(v)
    author_list = sorted(authors.values(), key=lambda x: (-x["heat"], -x["play"]))[:8]
    timeline_list = []
    for day in sorted(timeline.keys(), reverse=True)[:10]:
        items = sorted(timeline[day], key=lambda x: -int(x.get("heat") or 0))
        timeline_list.append({"date": day, "items": items[:4], "count": len(items)})
    total_play = sum(int(v.get("play") or 0) for v in videos)
    total_like = sum(int(v.get("like") or 0) for v in videos)
    avg_heat = int(round(sum(int(v.get("heat") or 0) for v in videos) / len(videos))) if videos else 0
    return {
        "keyword": keyword,
        "begin": begin,
        "end": end,
        "videos": videos,
        "authors": author_list,
        "timeline": timeline_list,
        "source": source,
        "notice": notice,
        "generated_at": now(),
        "stats": {
            "count": len(videos),
            "total_play": total_play,
            "total_like": total_like,
            "avg_heat": avg_heat,
            "top_author": author_list[0]["author"] if author_list else "暂无",
            "top_video": videos[0] if videos else None,
        },
        "trend": hot_trend(keyword),
    }


def hot_trend(keyword, limit=12):
    rows = []
    try:
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        cur.execute("""CREATE TABLE IF NOT EXISTS hot_snapshots(
            id INTEGER PRIMARY KEY AUTOINCREMENT, keyword TEXT, begin_date TEXT, end_date TEXT,
            heat INTEGER, video_count INTEGER, total_play INTEGER, created_at TEXT)""")
        cur.execute("SELECT heat,video_count,total_play,created_at FROM hot_snapshots"
                    " WHERE keyword=? ORDER BY id DESC LIMIT ?", (keyword, limit))
        rows = [{"heat": r[0], "count": r[1], "play": r[2], "created_at": r[3]}
                for r in cur.fetchall()][::-1]
        conn.close()
    except Exception:
        pass
    return rows


def save_hot_snapshot(result):
    try:
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        cur.execute("""CREATE TABLE IF NOT EXISTS hot_snapshots(
            id INTEGER PRIMARY KEY AUTOINCREMENT, keyword TEXT, begin_date TEXT, end_date TEXT,
            heat INTEGER, video_count INTEGER, total_play INTEGER, created_at TEXT)""")
        stats = result.get("stats") or {}
        cur.execute("INSERT INTO hot_snapshots(keyword,begin_date,end_date,heat,video_count,total_play,created_at)"
                    " VALUES(?,?,?,?,?,?,?)",
                    (result.get("keyword", ""), result.get("begin", ""), result.get("end", ""),
                     stats.get("avg_heat", 0), stats.get("count", 0), stats.get("total_play", 0), now()))
        conn.commit()
        conn.close()
    except Exception:
        pass


def hot_words(limit=12):
    if (HOT_WORDS_CACHE["items"] and time.time() - HOT_WORDS_CACHE["ts"] < 600
            and HOT_WORDS_CACHE["limit"] >= limit):
        return HOT_WORDS_CACHE["items"][:limit]
    out = []
    try:
        url = "https://api.bilibili.com/x/web-interface/search/square?limit=%d" % max(3, min(20, limit))
        d = json.loads(http_get(url, bili_headers(""), timeout=4))
        items = (((d.get("data") or {}).get("trending") or {}).get("list") or [])
        for i, x in enumerate(items[:limit], 1):
            out.append({"rank": i, "keyword": normalize(x.get("show_name") or x.get("keyword") or ""),
                        "heat": int(x.get("heat_score") or 0)})
    except Exception:
        out = []
    if not out:
        try:
            d = json.loads(http_get("https://s.search.bilibili.com/main/hotword", bili_headers(""), timeout=4))
            for i, x in enumerate((d.get("list") or [])[:limit], 1):
                out.append({"rank": i, "keyword": normalize(x.get("show_name") or x.get("keyword") or ""),
                            "heat": int(x.get("heat_score") or 0)})
        except Exception:
            out = []
    if not out:
        out = [{"rank": i, "keyword": k, "heat": h}
               for i, (k, h) in enumerate(HOT_DEMO_TRENDING[:limit], 1)]
    HOT_WORDS_CACHE.update({"ts": time.time(), "limit": limit, "items": out})
    return out


def search_bili_videos(keyword, begin="", end="", pages=2, order="click", cookie=""):
    keyword = normalize(keyword)[:50]
    if not keyword:
        raise RuntimeError("请输入明星或关键词")
    cookie = ensure_buvid(cookie)
    mixin = cached_mixin_key(cookie)
    begin_s = end_s = 0
    bd = parse_day(begin)
    ed = parse_day(end)
    if bd:
        begin_s = int(bd.timestamp())
    if ed:
        end_s = int(ed.timestamp()) + 86399
    if begin_s and end_s and begin_s > end_s:
        raise RuntimeError("开始日期不能晚于结束日期")
    order = order if order in ("click", "pubdate", "totalrank", "dm", "stow") else "click"
    vids, seen = [], set()
    for page in range(1, max(1, min(5, int(pages or 2))) + 1):
        params = {"search_type": "video", "keyword": keyword, "page": page, "order": order}
        if begin_s:
            params["pubtime_begin_s"] = begin_s
        if end_s:
            params["pubtime_end_s"] = end_s
        signed = sign_wbi(params, mixin)
        url = "https://api.bilibili.com/x/web-interface/wbi/search/type?" + urllib.parse.urlencode(signed)
        d = json.loads(http_get(url, bili_headers(cookie), timeout=20))
        code = d.get("code")
        if code == -352 or code == -412:
            raise RuntimeError("B站风控（%s），请稍后再试或填写 Cookie" % code)
        if code != 0:
            raise RuntimeError("B站搜索失败：%s" % (d.get("message") or code))
        result = (d.get("data") or {}).get("result") or []
        for r in result:
            v = _normalize_search_video(r)
            if not v["bvid"] or v["bvid"] in seen:
                continue
            if begin_s and v["pubdate"] and v["pubdate"] < begin_s:
                continue
            if end_s and v["pubdate"] and v["pubdate"] > end_s:
                continue
            seen.add(v["bvid"])
            vids.append(v)
        if not result:
            break
    if not vids:
        raise RuntimeError("没有找到匹配视频，换个关键词或放宽时间范围试试")
    return _hot_result(keyword, vids, "live", begin, end)


def hot_demo(keyword, begin="", end="", notice=""):
    keyword = normalize(keyword) or "周杰伦"
    bd, ed = parse_day(begin), parse_day(end)
    now_ts = int(time.time())
    if bd and ed:
        start, span = int(bd.timestamp()), max(1, int((ed - bd).total_seconds()))
    elif bd:
        start, span = int(bd.timestamp()), 30 * 86400
    else:
        start, span = now_ts - 30 * 86400, 30 * 86400
    videos = []
    for i, (title, author, play, like, danmaku, review, days, duration, bvid) in enumerate(HOT_DEMO_VIDEOS):
        pub = start + int(span * (i + 1) / (len(HOT_DEMO_VIDEOS) + 1)) if bd else now_ts - days * 86400
        v = {
            "bvid": bvid, "title": ("%s · %s" % (keyword, title)) if i != 0 else title,
            "author": author, "play": play, "like": like, "danmaku": danmaku,
            "review": review, "favorites": int(like * 0.4), "pubdate": pub,
            "pub_date": datetime.fromtimestamp(pub).strftime("%Y-%m-%d"),
            "duration": duration, "pic": "", "description": "演示数据：用于体验热点搜索、时间窗与视频擂台。",
            "url": "https://www.bilibili.com/video/" + bvid,
        }
        v["heat"] = heat_score(v)
        v["heat_level"] = heat_level(v["heat"])
        videos.append(v)
    return _hot_result(keyword, videos, "demo", begin, end, notice)


def run_hotspot(form):
    get = lambda k, d="": (form.get(k, [d])[0] or d)
    STATE["hot_trace"] = []
    add_trace("hot_trace", "Reason", "ok", "识别关键词与时间范围，选择热点搜索与排序")
    cfg = {"keyword": get("keyword").strip(), "begin": get("begin").strip(),
           "end": get("end").strip(), "pages": get("pages", "2"),
           "order": get("order", "click"), "cookie": get("cookie", "").strip()}
    if not cfg["keyword"]:
        add_trace("hot_trace", "Observe-Error", "err", "关键词为空，停止热点检索")
        with LOCK:
            STATE["hot_status"] = "请输入明星、事件或关键词。"
            STATE["hot_status_kind"] = "err"
            STATE["active_tab"] = "hotspot"
        return
    prev = STATE.get("cfg") or {}
    cookie = cfg["cookie"] or prev.get("cookie", "")
    with LOCK:
        STATE["hot_cfg"] = {k: cfg[k] for k in ["keyword", "begin", "end", "pages", "order"]}
        STATE["hot_status"] = "正在搜索 B站热点，请稍候……"
        STATE["hot_status_kind"] = "ok"
        STATE["active_tab"] = "hotspot"
    demo = get("demo", "0") == "1"
    try:
        if demo:
            result = hot_demo(cfg["keyword"], cfg["begin"], cfg["end"])
            status, kind = "演示模式：已生成一组可交互的热点数据。", "ok"
            add_trace("hot_trace", "Act-Search", "ok", "使用内置热点演示样本")
        else:
            result = search_bili_videos(cfg["keyword"], cfg["begin"], cfg["end"],
                                        cfg["pages"], cfg["order"], cookie)
            save_hot_snapshot(result)
            result["trend"] = hot_trend(cfg["keyword"])
            status, kind = "已从B站实时搜索：%s｜%d 条相关视频" % (cfg["keyword"], len(result["videos"])), "ok"
            add_trace("hot_trace", "Act-Search", "ok", "实时检索返回 %d 条视频" % len(result["videos"]))
    except Exception as e:
        result = hot_demo(cfg["keyword"], cfg["begin"], cfg["end"], str(e))
        status, kind = "实时搜索失败，已切换演示数据：%s" % e, "warn"
        add_trace("hot_trace", "Observe-Error", "warn", "实时检索失败，切换演示数据：%s" % str(e)[:100])
    add_trace("hot_trace", "Answer", kind, "热点结果已生成：%d 条视频" % len(result.get("videos", [])))
    with LOCK:
        STATE["hot"] = result
        STATE["hot_status"] = status
        STATE["hot_status_kind"] = kind
        STATE["hot_pick"] = None
        STATE["cfg"] = dict(prev, cookie=cookie)


def random_hot_pick():
    h = STATE.get("hot")
    if not h or not h.get("videos"):
        with LOCK:
            STATE["hot_status"] = "先搜索一个关键词，再开热点盲盒。"
            STATE["hot_status_kind"] = "warn"
            STATE["active_tab"] = "hotspot"
        return
    with LOCK:
        STATE["hot_pick"] = random.choice(h["videos"])
        STATE["active_tab"] = "hotspot"


def hotspot_markdown():
    h = STATE.get("hot")
    if not h:
        return "暂无热点数据。".encode("utf-8")
    s = h["stats"]
    L = ["# B站热点战报 · %s" % h["keyword"], ""]
    L.append("- 时间范围：%s 至 %s" % (h.get("begin") or "不限", h.get("end") or "不限"))
    L.append("- 数据来源：%s" % ("B站实时搜索" if h.get("source") == "live" else "演示数据"))
    L.append("- 生成时间：%s" % h.get("generated_at", ""))
    L.append("- 相关视频：%d 条｜总播放：%s｜平均热度：%d/100" %
             (s["count"], fmt_num(s["total_play"]), s["avg_heat"]))
    L.append("")
    L.append("## 最热视频")
    top = s.get("top_video")
    if top:
        L.append("- **%s**（%s）" % (top["title"], top["author"]))
        L.append("  - 播放 %s｜点赞 %s｜热度 %d/100" % (fmt_num(top["play"]), fmt_num(top["like"]), top["heat"]))
        L.append("  - %s" % top["url"])
    L.append("")
    L.append("## 热门视频 Top10")
    L.append("| # | 视频 | UP主 | 播放 | 热度 |")
    L.append("|---|---|---|---:|---:|")
    for i, v in enumerate(h["videos"][:10], 1):
        L.append("| %d | %s | %s | %s | %d |" % (i, v["title"].replace("|", "｜"), v["author"],
                                                  fmt_num(v["play"]), v["heat"]))
    L.append("")
    L.append("## UP主擂台")
    for a in h["authors"][:5]:
        L.append("- %s：%d 条，热度 %d" % (a["author"], a["count"], a["heat"]))
    L.append("")
    L.append("## 时间线")
    for d in h["timeline"]:
        L.append("- **%s**：%d 条，最高热度 %d" % (d["date"], d["count"], d["items"][0]["heat"] if d["items"] else 0))
    return ("\n".join(L)).encode("utf-8")


def resolve_dynamic(did, cookie=""):
    try:
        url = "https://api.bilibili.com/x/polymer/web-dynamic/v1/detail?id=" + str(did)
        d = json.loads(http_get(url, bili_headers(cookie)))
        item = (d.get("data") or {}).get("item") or {}
        md = (item.get("modules") or {}).get("module_dynamic") or {}
        arch = (md.get("major") or {}).get("archive") or {}
        if arch.get("bvid"):
            return arch["bvid"]
        for u in [(md.get("opus") or {}).get("jump_url", "")]:
            m = re.search(r"(BV[0-9A-Za-z]{10})", u or "")
            if m:
                return m.group(1)
    except Exception:
        pass
    return ""


def extract_bvid(text, cookie=""):
    text = (text or "").strip()
    if not text:
        return ""
    if re.match(r"^BV[0-9A-Za-z]{10}$", text):
        return text
    if re.match(r"^av\d+$", text, re.I):
        return text
    m = re.search(r"(BV[0-9A-Za-z]{10})", text)
    if m:
        return m.group(1)
    m = re.search(r"av(\d+)", text, re.I)
    if m:
        return "av" + m.group(1)
    m = re.search(r"(?:t\.bilibili\.com|bilibili\.com/opus)/(\d+)", text)
    if m:
        return resolve_dynamic(m.group(1), cookie)
    if text.startswith("http"):
        try:
            req = urllib.request.Request(text, headers={"User-Agent": UA_PC})
            with urllib.request.urlopen(req, timeout=15) as r:
                final = r.geturl()
            m = re.search(r"(BV[0-9A-Za-z]{10})", final)
            if m:
                return m.group(1)
        except Exception:
            pass
    return ""


def bili_video_info(bvid, cookie):
    if bvid.lower().startswith("av"):
        url = "https://api.bilibili.com/x/web-interface/view?aid=" + bvid[2:]
    else:
        url = "https://api.bilibili.com/x/web-interface/view?bvid=" + bvid
    d = json.loads(http_get(url, bili_headers(cookie)))
    if d.get("code") != 0:
        raise RuntimeError("视频信息获取失败：code=%s %s" % (d.get("code"), d.get("message")))
    data = d["data"]
    return {
        "aid": data["aid"], "bvid": data.get("bvid", bvid),
        "title": data.get("title", ""), "owner": (data.get("owner") or {}).get("name", ""),
        "view": data.get("stat", {}).get("view", 0),
        "reply": data.get("stat", {}).get("reply", 0),
    }


def _mk_comment(r, platform, aid, is_sub, root_id=""):
    msg = normalize((r.get("content") or {}).get("message", ""))
    ctime = r.get("ctime") or 0
    return {
        "platform": platform, "text": msg,
        "user": (r.get("member") or {}).get("uname", ""),
        "time": datetime.fromtimestamp(ctime).strftime("%Y-%m-%d %H:%M") if ctime else "",
        "like": r.get("like", 0), "rpid": str(r.get("rpid", "")),
        "aid": str(aid), "is_sub": is_sub, "root": root_id,
    }


def fetch_sub_replies(aid, root_rpid, cookie, max_pages=2):
    out = []
    for pn in range(1, max_pages + 1):
        url = ("https://api.bilibili.com/x/v2/reply/reply?oid=%s&type=1&root=%s&ps=20&pn=%s"
               % (aid, root_rpid, pn))
        try:
            d = json.loads(http_get(url, bili_headers(cookie)))
        except Exception:
            break
        if d.get("code") != 0:
            break
        reps = (d.get("data") or {}).get("replies") or []
        if not reps:
            break
        for r in reps:
            out.append(_mk_comment(r, "B站", aid, True, root_rpid))
        if len(reps) < 20:
            break
    return out


def is_cookie_error(exc):
    text = str(exc or "")
    return any(token in text for token in (
        "Cookie", "cookie", "未登录", "风控", "-352", "-412", "-401",
    ))


def is_network_error(exc):
    return isinstance(exc, (TimeoutError, ConnectionError, urllib.error.URLError)) or any(
        token in str(exc or "").lower() for token in ("timed out", "timeout", "connection reset", "network")
    )


def fetch_comments_with_scope(bvid, cookie, max_pages=3, include_sub=True):
    """Fetch public comments, with an explicit no-Cookie scope note and Cookie fallback."""
    user_cookie = (cookie or "").strip()
    try:
        raw, info, pages_done = fetch_bili_comments(bvid, cookie, max_pages, include_sub)
        note = "" if user_cookie else "未配置 Cookie：仅采集公开可见范围，结果可能不完整。"
        return raw, info, pages_done, note
    except Exception as exc:
        if user_cookie and is_cookie_error(exc):
            try:
                raw, info, pages_done = fetch_bili_comments(bvid, "", max_pages, include_sub)
                return raw, info, pages_done, "Cookie 失效或权限不足：已自动切换公开可见范围，结果可能不完整。"
            except Exception as retry_exc:
                raise RuntimeError("Cookie 失效，公开范围重试失败：%s" % retry_exc)
        if is_network_error(exc):
            raise RuntimeError("网络/接口错误：%s。请检查网络或稍后点击“开始分析”重试。" % exc)
        raise


def fetch_bili_comments(bvid, cookie, max_pages=3, include_sub=True):
    cookie = ensure_buvid(cookie)
    info = bili_video_info(bvid, cookie)
    aid = info["aid"]
    mixin = get_mixin_key(cookie)
    out = []
    seen_rpid = set()
    offset = ""
    pages_done = 0
    for _ in range(max(1, max_pages)):
        params = {
            "oid": aid, "type": 1, "mode": 3, "plat": 1,
            "web_location": 1315875, "ps": 20,
            "pagination_str": json.dumps({"offset": offset}, separators=(",", ":")),
        }
        signed = sign_wbi(params, mixin)
        url = "https://api.bilibili.com/x/v2/reply/wbi/main?" + urllib.parse.urlencode(signed)
        d = json.loads(http_get(url, bili_headers(cookie), timeout=20))
        code = d.get("code")
        if code != 0:
            if code in (-352, -412, -401):
                raise RuntimeError("B站触发风控/未登录（code=%s）。请粘贴最新且已登录的 Cookie。" % code)
            raise RuntimeError("评论接口错误：code=%s %s" % (code, d.get("message")))
        data = d.get("data") or {}
        reps = list(data.get("replies") or []) + list(data.get("top_replies") or [])
        for r in reps:
            rpid = str(r.get("rpid", ""))
            if rpid and rpid in seen_rpid:
                continue
            if rpid:
                seen_rpid.add(rpid)
            out.append(_mk_comment(r, "B站", aid, False))
            if include_sub and r.get("rcount", 0):
                for sc in fetch_sub_replies(aid, rpid, cookie, max_pages=3):
                    if sc["rpid"] and sc["rpid"] not in seen_rpid:
                        seen_rpid.add(sc["rpid"])
                        out.append(sc)
                    if len(out) >= 2000:
                        break
        cur = data.get("cursor") or {}
        pages_done += 1
        if cur.get("is_end"):
            break
        next_offset = ((cur.get("pagination_reply") or {}).get("next_offset")) or ""
        if not next_offset:
            break
        offset = next_offset
        time.sleep(0.6)
    return out, info, pages_done


# ---------------- 清洗 / 去重 / 对账 ----------------
def clean_and_dedup(raw):
    total = len(raw)
    seen = set()
    clean = []
    failed = deduped = 0
    for c in raw:
        t = normalize(c.get("text", ""))
        if len(t) < 2:
            failed += 1
            continue
        if c.get("rpid"):
            key = "%s|%s|%s" % (c.get("platform", ""), c.get("rpid"), t)
        else:
            key = t
        h = hashlib.md5(key.encode("utf-8")).hexdigest()
        if h in seen:
            deduped += 1
            continue
        seen.add(h)
        cc = dict(c)
        cc["text"] = t
        cc["hash"] = h
        clean.append(cc)
    stats = {
        "total": total, "inserted": len(clean), "deduped": deduped, "failed": failed,
        "ok": (len(clean) + deduped + failed == total),
        "top": sum(1 for c in clean if not c.get("is_sub")),
        "sub": sum(1 for c in clean if c.get("is_sub")),
    }
    return clean, stats


# ---------------- 规则兜底 ----------------
def rule_polarity(text):
    pos = neg = 0
    for w in POS:
        s = 0
        while True:
            i = text.find(w, s)
            if i < 0:
                break
            neg += 1 if (i > 0 and text[i - 1] in NEGATION) else 0
            pos += 0 if (i > 0 and text[i - 1] in NEGATION) else 1
            s = i + 1
    for w in NEG:
        s = 0
        while True:
            i = text.find(w, s)
            if i < 0:
                break
            pos += 1 if (i > 0 and text[i - 1] in NEGATION) else 0
            neg += 0 if (i > 0 and text[i - 1] in NEGATION) else 1
            s = i + 1
    return pos, neg


def rule_item(text):
    pos, neg = rule_polarity(text)
    lab = "正面" if pos > neg else ("负面" if neg > pos else "中性")
    matched = [k for k, ws in ASPECT_KEYWORDS.items() if any(w in text for w in ws)]
    if not matched:
        matched = ["其他"]
    intensity = min(5, max(1, abs(pos - neg)))
    if lab == "负面":
        intensity = min(5, 2 + abs(neg - pos))
    hits = [w for w in POS + NEG if w in text][:4]
    return {"sentiment": lab, "aspects": matched, "intensity": intensity,
            "reason": "命中词：" + "/".join(hits) if hits else "无明显情感词",
            "evidence": "/".join(hits), "by": "rule"}


# ---------------- 大模型分析 ----------------
def llm_chat(messages, cfg, json_mode=False, timeout=90):
    key = llm_key(cfg)
    if not key:
        return None
    oc = load_opencode_llm()
    lc = load_local_config()
    base = ((cfg or {}).get("base") or os.environ.get("LLM_BASE") or oc["base"] or lc["base"]
            or "https://openai.cuc.edu.cn/v1/chat/completions")
    model = ((cfg or {}).get("model") or os.environ.get("LLM_MODEL") or oc["model"] or lc["model"]
             or "cuc/deepseek")
    payload = {"model": model, "messages": messages, "temperature": 0.2}
    if json_mode:
        payload["response_format"] = {"type": "json_object"}
    try:
        d = http_post_json(base, payload, {
            "Content-Type": "application/json", "Authorization": "Bearer " + key,
        }, timeout=timeout)
        return d["choices"][0]["message"]["content"]
    except urllib.error.HTTPError as e:
        try:
            body = e.read().decode("utf-8", "ignore")
        except Exception:
            body = ""
        LAST_LLM_ERR["msg"] = "HTTP %s %s" % (e.code, body[:160])
        return None
    except Exception as e:
        LAST_LLM_ERR["msg"] = "%s %s" % (type(e).__name__, str(e)[:120])
        return None


def llm_analyze_chunk(texts, cfg):
    sys_prompt = (
        "你是中文舆情分析师。对每条评论判断：\n"
        "1) sentiment：正面/中性/负面；\n"
        "2) intensity：1-5 的强度整数；\n"
        "3) aspects：从 [" + "/".join(ALLOWED) + "] 中选 1-3 个，无法归类用“其他”；\n"
        "4) reason：不超过 20 字的中文理由。\n"
        "只输出 JSON：{\"results\":[{\"id\":0,\"sentiment\":\"负面\",\"intensity\":4,"
        "\"aspects\":[\"剪辑制作\"],\"reason\":\"节奏拖沓\"}]}"
    )
    user = json.dumps({"comments": [{"id": i, "text": t} for i, t in enumerate(texts)]},
                      ensure_ascii=False)
    raw = llm_chat([{"role": "system", "content": sys_prompt},
                    {"role": "user", "content": user}], cfg, json_mode=True)
    if not raw:
        return {}
    try:
        obj = json.loads(raw)
        arr = obj.get("results") or obj.get("data") or []
        out = {}
        for r in arr:
            try:
                i = int(r.get("id"))
            except Exception:
                continue
            senti = r.get("sentiment")
            if senti not in ("正面", "中性", "负面"):
                senti = "中性"
            asp = [a for a in (r.get("aspects") or []) if a in ALLOWED] or ["其他"]
            try:
                inten = int(r.get("intensity") or 3)
            except Exception:
                inten = 3
            out[i] = {"sentiment": senti, "aspects": asp[:3],
                      "intensity": max(1, min(5, inten)),
                      "reason": str(r.get("reason") or "")[:40],
                      "evidence": str(r.get("reason") or "")[:40], "by": "llm"}
        return out
    except Exception:
        return {}


def analyze_comments(clean, cfg):
    use_llm = bool(llm_key(cfg)) and (cfg or {}).get("engine") != "rule"
    if not use_llm:
        for c in clean:
            c.update(rule_item(c["text"]))
        return False
    size = int((cfg or {}).get("batch") or 15)
    chunks = [clean[i:i + size] for i in range(0, len(clean), size)]
    results = {}
    success = 0
    try:
        with ThreadPoolExecutor(max_workers=4) as ex:
            futs = {ex.submit(llm_analyze_chunk, [c["text"] for c in ch], cfg): ch for ch in chunks}
            for f in as_completed(futs):
                ch = futs[f]
                try:
                    res = f.result()
                except Exception:
                    res = {}
                for idx, r in res.items():
                    if 0 <= idx < len(ch):
                        results[ch[idx]["hash"]] = r
                        success += 1
    except Exception:
        pass
    for c in clean:
        r = results.get(c["hash"])
        if r:
            c.update(r)
        else:
            c.update(rule_item(c["text"]))
    return success > 0


# ---------------- 聚合 / 洞察 ----------------
def aggregate(clean):
    aspects = {k: {"正面": 0, "中性": 0, "负面": 0, "intensity": 0,
                   "neg_ex": [], "pos_ex": []} for k in ALLOWED}
    overall = {"正面": 0, "中性": 0, "负面": 0}
    for c in clean:
        lab = c.get("sentiment", "中性")
        overall[lab] += 1
        for a in c.get("aspects") or ["其他"]:
            d = aspects.setdefault(a, {"正面": 0, "中性": 0, "负面": 0, "intensity": 0,
                                       "neg_ex": [], "pos_ex": []})
            d[lab] += 1
            if lab == "负面":
                d["intensity"] += c.get("intensity", 3)
                if len(d["neg_ex"]) < 4:
                    d["neg_ex"].append(c)
            if lab == "正面" and len(d["pos_ex"]) < 3:
                d["pos_ex"].append(c)
    for d in aspects.values():
        d["total"] = d["正面"] + d["中性"] + d["负面"]
        d["neg_ratio"] = d["负面"] / d["total"] if d["total"] else 0.0
        d["pos_ratio"] = d["正面"] / d["total"] if d["total"] else 0.0
    return overall, aspects


def compute_risk(overall, aspects, total):
    neg = overall["负面"]
    neg_ratio = neg / total if total else 0.0
    worst, wr = None, 0.0
    for k, d in aspects.items():
        if d["total"] >= 3 and d["neg_ratio"] > wr:
            worst, wr = k, d["neg_ratio"]
    level = "低"
    if neg_ratio >= 0.4 or (worst and wr >= 0.5):
        level = "高"
    elif neg_ratio >= 0.2 or (worst and wr >= 0.33):
        level = "中"
    if worst:
        reason = ("整体负面占比 %.0f%%，其中「%s」最集中（负面 %.0f%%，%d 条）。"
                  % (neg_ratio * 100, worst, wr * 100, aspects[worst]["负面"]))
    else:
        reason = "整体负面占比 %.0f%%，暂无明显集中吐槽。" % (neg_ratio * 100)
    return {"level": level, "reason": reason, "neg_ratio": neg_ratio, "worst": worst}


def rule_insights(clean, aspects, risk):
    negs = sorted([c for c in clean if c.get("sentiment") == "负面"],
                  key=lambda x: (-(x.get("intensity") or 0), -(x.get("like") or 0)))
    themes = []
    for k, d in sorted(aspects.items(), key=lambda kv: kv[1]["neg_ratio"], reverse=True):
        if d["total"] >= 2 and d["负面"] > 0:
            ex = d["neg_ex"][0]["text"] if d["neg_ex"] else ""
            themes.append({"theme": k, "count": d["负面"],
                           "evidence": ex[:60]})
    replies = []
    for c in negs[:3]:
        replies.append({"comment": c["text"][:80],
                        "reply": "抱歉给你带来不好的体验，你提到的“%s”我们已记录，会在下期重点改进，感谢反馈。"
                                 % ("、".join(c.get("aspects") or ["问题"]))})
    advice = {
        "内容质量": "减少跟风选题，补充独家信息与案例深度，开头明确本期价值点。",
        "剪辑制作": "优化节奏与转场，减少无效时长，检查音画质与字幕错漏。",
        "价格付费": "说明定价依据，提供试看/分层会员或限时优惠。",
        "态度互动": "固定回复时段与话术模板，对合理批评先共情再解释。",
        "广告推广": "降低广告密度、前置标注，选择与内容调性匹配的合作。",
        "其他": "补充关键词表，把未归类诉求纳入下一轮分析。",
    }
    suggestions = []
    for t in themes[:2]:
        suggestions.append(advice.get(t["theme"], advice["其他"]))
    if not suggestions:
        suggestions.append("整体口碑较好，保持节奏，并主动收集正向评论用于二次传播。")
    topics = []
    for k, d in aspects.items():
        if d["total"] >= 2 and d["pos_ratio"] >= 0.5:
            topics.append("围绕「%s」做进阶/答疑内容，承接正向口碑。" % k)
    for t in themes[:1]:
        topics.append("就「%s」的争议做一期说明或改进对比，转化负面情绪。" % t["theme"])
    topics.append("发起“下期想看什么”投票，提升互动与粘性。")
    return {"themes": themes[:5], "replies": replies,
            "suggestions": suggestions[:3], "topics": topics[:3],
            "summary": risk["reason"], "by": "rule"}


def llm_insights(clean, aspects, overall, risk, cfg):
    if not llm_key(cfg):
        return rule_insights(clean, aspects, risk)
    negs = sorted([c for c in clean if c.get("sentiment") == "负面"],
                  key=lambda x: (-(x.get("intensity") or 0), -(x.get("like") or 0)))[:12]
    stat_lines = []
    for k in ALLOWED:
        d = aspects.get(k)
        if d and d["total"]:
            stat_lines.append("%s: 负%d/共%d(%.0f%%)" % (k, d["负面"], d["total"], d["neg_ratio"] * 100))
    sys_prompt = (
        "你是资深创作者运营顾问。基于评论分析数据，输出 JSON：\n"
        "{\"summary\":\"一句话总体结论\",\"themes\":[{\"theme\":\"吐槽主题\",\"count\":整数,\"evidence\":\"代表性评论\"}],"
        "\"replies\":[{\"comment\":\"负面评论\",\"reply\":\"真诚、具体、可执行的回复话术\"}],"
        "\"suggestions\":[\"行动建议1\",\"建议2\",\"建议3\"],"
        "\"topics\":[\"下期选题1\",\"选题2\",\"选题3\"]}\n"
        "要求：中文；themes 最多5个；replies 针对最尖锐的3条；建议要具体可执行。"
    )
    user = json.dumps({
        "总数": len(clean), "情感": overall, "风险": risk, "方面": stat_lines,
        "负面评论样例": [{"text": c["text"][:100], "like": c.get("like", 0),
                          "aspects": c.get("aspects")} for c in negs],
    }, ensure_ascii=False)
    raw = llm_chat([{"role": "system", "content": sys_prompt},
                    {"role": "user", "content": user}], cfg, json_mode=True)
    if not raw:
        return rule_insights(clean, aspects, risk)
    try:
        obj = json.loads(raw)
        fb = rule_insights(clean, aspects, risk)
        return {
            "summary": obj.get("summary") or fb["summary"],
            "themes": (obj.get("themes") or fb["themes"])[:5],
            "replies": (obj.get("replies") or fb["replies"])[:5],
            "suggestions": (obj.get("suggestions") or fb["suggestions"])[:3],
            "topics": (obj.get("topics") or fb["topics"])[:3],
            "by": "llm",
        }
    except Exception:
        return rule_insights(clean, aspects, risk)


def analyze(clean, cfg):
    LAST_LLM_ERR["msg"] = ""
    used_llm = analyze_comments(clean, cfg)
    overall, aspects = aggregate(clean)
    risk = compute_risk(overall, aspects, len(clean))
    insights = llm_insights(clean, aspects, overall, risk, cfg)
    err = LAST_LLM_ERR["msg"] if (llm_key(cfg) and not used_llm) else ""
    return {"total": len(clean), "overall": overall, "aspects": aspects,
            "risk": risk, "insights": insights, "used_llm": used_llm, "llm_error": err}


# ---------------- SQLite ----------------
def save_to_db(clean, stats, meta):
    try:
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        cur.execute("""CREATE TABLE IF NOT EXISTS comments(
            id INTEGER PRIMARY KEY AUTOINCREMENT, hash TEXT UNIQUE, platform TEXT,
            rpid TEXT, text TEXT, sentiment TEXT, aspects TEXT, reason TEXT, created_at TEXT)""")
        cur.execute("""CREATE TABLE IF NOT EXISTS fetch_logs(
            id INTEGER PRIMARY KEY AUTOINCREMENT, bvid TEXT, title TEXT, total INTEGER,
            inserted INTEGER, deduped INTEGER, failed INTEGER, created_at TEXT)""")
        for c in clean:
            try:
                cur.execute("INSERT INTO comments(hash,platform,rpid,text,sentiment,aspects,reason,created_at)"
                            " VALUES(?,?,?,?,?,?,?,?)",
                            (c["hash"], c.get("platform", ""), c.get("rpid", ""), c["text"],
                             c.get("sentiment", ""), ",".join(c.get("aspects") or []),
                             c.get("reason", ""), now()))
            except sqlite3.IntegrityError:
                pass
        cur.execute("INSERT INTO fetch_logs(bvid,title,total,inserted,deduped,failed,created_at)"
                    " VALUES(?,?,?,?,?,?,?)",
                    (meta.get("bvid", ""), meta.get("title", ""), stats["total"],
                     stats["inserted"], stats["deduped"], stats["failed"], now()))
        conn.commit()
        conn.close()
    except Exception:
        pass


# ---------------- 图表 ----------------
COLORS = {"正面": "#2e9e5b", "中性": "#9aa0a6", "负面": "#d9534f"}
RISK_COLOR = {"高": "#d9534f", "中": "#e0a106", "低": "#2e9e5b"}


def svg_donut(counts):
    total = sum(counts.values()) or 1
    cx = cy = 60
    r = 44
    sw = 20
    circ = 2 * math.pi * r
    p = ['<svg viewBox="0 0 120 120" width="150" height="150">']
    p.append('<circle cx="%d" cy="%d" r="%d" fill="none" stroke="#eef0f2" stroke-width="%d"/>' % (cx, cy, r, sw))
    off = 0.0
    for lab in ["正面", "中性", "负面"]:
        v = counts.get(lab, 0)
        if v <= 0:
            continue
        dash = (v / total) * circ
        p.append('<circle cx="%d" cy="%d" r="%d" fill="none" stroke="%s" stroke-width="%d" '
                 'stroke-dasharray="%.2f %.2f" stroke-dashoffset="%.2f" transform="rotate(-90 %d %d)"/>'
                 % (cx, cy, r, COLORS[lab], sw, dash, circ - dash, -off, cx, cy))
        off += dash
    p.append("</svg>")
    return "".join(p)


def bars_html(aspects):
    maxt = max([aspects[k]["total"] for k in ALLOWED] + [1])
    rows = []
    for k in ALLOWED:
        d = aspects.get(k)
        if not d or d["total"] == 0:
            continue
        seg = []
        for lab in ["正面", "中性", "负面"]:
            v = d[lab]
            if v <= 0:
                continue
            seg.append('<span class="yj-seg" style="width:%.2f%%;background:%s" title="%s %d"></span>'
                       % (v / maxt * 100, COLORS[lab], lab, v))
        rows.append(
            '<div class="yj-bar-row"><div class="yj-label">%s</div><div class="yj-track">%s</div>'
            '<div class="yj-bar-num">负 %d / 共 %d（%.0f%%）</div></div>'
            % (html.escape(k), "".join(seg), d["负面"], d["total"], d["neg_ratio"] * 100))
    return "".join(rows) or '<p class="text-muted">暂无方面数据。</p>'


# ---------------- 渲染 ----------------
UI_CSS = """
html{background:#f3ede2}
body{background:radial-gradient(circle at 8% 4%,#fffaf0 0,#f3ede2 42%,#ece4d7 100%);
 color:#2e2b26;font-family:Neucha,"Microsoft YaHei","PingFang SC",sans-serif;line-height:1.7}
h1,h2,h3,h4,h5,h6{font-family:Neucha,"Microsoft YaHei","PingFang SC",sans-serif}
.container{max-width:1120px;margin:0 auto;padding:0 1rem 2rem}
.yj-nav{margin:1rem auto .6rem;padding:.45rem 1rem;background:#fffdf8}
.yj-nav .nav-brand h3{margin:.2rem 0;font-size:1.35rem}
.yj-nav .nav-brand a{text-decoration:none}
.yj-nav-links{display:flex;gap:1rem;flex-wrap:wrap;margin:0;padding:0;list-style:none}
.yj-hero{padding:1.5rem 1.7rem;background:linear-gradient(120deg,#fffdf8,#f6ead7)}
.yj-hero h1{font-size:2.3rem;line-height:1.15;margin:.5rem 0}
.yj-hero .text-lead{font-size:1.05rem;max-width:44rem}
.yj-hero-card{margin:0;background:#fffaf0}
.yj-tabs{margin-top:1rem}
.yj-tabs>label{font-size:1.05rem;padding:.6rem .9rem}
.yj-section{margin:1rem 0}
.yj-grid-4{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:1rem}
.yj-grid-2{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:1rem}
.yj-grid-3{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:1rem}
.yj-muted{color:#6c757d}
.yj-small{font-size:.86rem}
.yj-donut{display:flex;justify-content:center;align-items:center;min-height:170px}
.yj-bar-row{display:grid;grid-template-columns:6.2rem 1fr 9.5rem;gap:.6rem;align-items:center;margin:.55rem 0}
.yj-bar-row .yj-label{font-size:.9rem;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.yj-track{height:1rem;background:#eee7da;border:1px solid #d7cec0;overflow:hidden;display:flex}
.yj-seg{display:block;height:100%}
.yj-bar-num{font-size:.82rem;color:#6c757d;text-align:right}
.yj-scroll{max-height:430px;overflow:auto}
.yj-pre{white-space:pre-wrap;line-height:1.7}
.yj-cover{width:100%;aspect-ratio:16/9;object-fit:cover;border:2px solid #41403e;background:#f1eadf}
.yj-cover-ph{display:flex;align-items:center;justify-content:center;width:100%;aspect-ratio:16/9;
 border:2px solid #41403e;background:repeating-linear-gradient(45deg,#f5eddf,#f5eddf 12px,#efe5d4 12px,#efe5d4 24px);
 color:#6c757d;font-size:.9rem;text-align:center;padding:1rem}
.yj-heat{margin:.4rem 0 .8rem}
.yj-heat .progress{margin:0}
.yj-heat .bar{background:#0b74d5}
.yj-reply{margin:.6rem 0;background:#fffaf0}
.yj-empty{padding:1.6rem;text-align:center;color:#6c757d}
.yj-word-card{margin:0;height:100%}
.yj-word-card .card-body{padding:1rem}
.yj-word-card h4{margin:0 0 .4rem;font-size:1rem;line-height:1.35}
.yj-top-video{background:#fffaf0}
.yj-timeline-date{font-weight:700;color:#0b74d5;white-space:nowrap}
.yj-center{text-align:center}
.yj-actions{display:flex;gap:.6rem;flex-wrap:wrap;align-items:center}
.yj-actions form{display:inline-block;margin:0}
.yj-actions .paper-btn{margin-bottom:.4rem}
.yj-tabs .content{padding-top:1rem}
.yj-site-footer{text-align:center;color:#6c757d;font-size:.85rem;padding:1.5rem 1rem}
.yj-kicker{letter-spacing:.12em;text-transform:uppercase;font-size:.78rem;color:#6c757d}
.yj-spark{width:100%;height:84px;display:block}
@media(max-width:760px){
  .yj-grid-4,.yj-grid-3,.yj-grid-2{grid-template-columns:1fr}
  .yj-hero h1{font-size:1.8rem}
  .yj-bar-row{grid-template-columns:4.5rem 1fr}
  .yj-bar-num{grid-column:1/3;text-align:left}
  .yj-nav-links{font-size:.9rem;gap:.65rem}
}
"""

HEAD = ('<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        '<title>舆见 · B站热点百宝箱</title><style>' + PAPER_CSS + UI_CSS + '</style></head><body>')

UI_JS = """
<script>
(function(){
  document.querySelectorAll('[data-tab]').forEach(function(a){
    a.addEventListener('click',function(e){
      e.preventDefault();
      var id=a.getAttribute('data-tab');
      var r=document.getElementById(id);
      if(r){r.checked=true; var c=document.getElementById('content'+id.replace('tab','')); if(c){c.scrollIntoView({behavior:'smooth',block:'start'});}}
    });
  });
})();
</script>
"""

FOOTER = ('<footer class="yj-site-footer">舆见 · 数据仅存本地 SQLite（yujian.db）· '
          'Cookie/Key 只驻留内存，不落盘 · UI: PaperCSS (ISC)</footer>' + UI_JS + '</body></html>')


def esc(value):
    return html.escape(str(value if value is not None else ""))


def alert_box(msg, kind="ok"):
    if not msg:
        return ""
    cls = {"ok": "success", "err": "danger", "warn": "warning"}.get(kind, "secondary")
    return '<div class="alert alert-%s">%s</div>' % (cls, esc(msg))


def mode_label():
    cfg = STATE.get("cfg") or {}
    a = []
    a.append("大模型：" + ("已配置" if llm_key(cfg) else "未配置（规则兜底）"))
    a.append("Cookie：" + ("已提供" if cfg.get("cookie") else "未提供"))
    return "；".join(a)


def header_html():
    return ('''
<nav class="border split-nav yj-nav">
  <div class="nav-brand"><h3><a href="/">舆见 <span class="text-muted">· B站热点百宝箱</span></a></h3></div>
  <ul class="inline yj-nav-links">
    <li><a href="#content1" data-tab="tab1">评论洞察</a></li>
    <li><a href="#content2" data-tab="tab2">热点百宝箱</a></li>
    <li><a href="#content3" data-tab="tab3">数据与隐私</a></li>
  </ul>
</nav>
<header class="paper yj-hero">
  <span class="badge secondary">B站热点百宝箱</span>
  <h1>看见一条视频，也看见它背后的热度。</h1>
  <p class="text-lead">评论抓取、方面级情感、热点雷达、时间窗最热视频，一站式本地分析。</p>
  <div class="yj-actions">
    <a class="paper-btn btn-primary" href="#content1" data-tab="tab1">分析一条视频</a>
    <a class="paper-btn btn-secondary" href="#content2" data-tab="tab2">打开热点百宝箱</a>
  </div>
</header>''')


def form_html():
    cfg = STATE.get("cfg") or {}
    st = STATE.get("status", "")
    kind = STATE.get("status_kind", "ok")
    return ('''
<section class="paper yj-section">
  <h2>① 抓取配置</h2>
  ''' + alert_box(st, kind) + '''
  <form method="post" action="/analyze">
    <div class="form-group">
      <label for="bvid">B站视频 / 动态链接、BV号</label>
      <input class="input-block" type="text" id="bvid" name="bvid"
             placeholder="粘贴视频/动态链接或 BV/av 号" value="%s">
      <p class="text-muted yj-small">支持 bilibili.com/video、t.bilibili.com 动态、BV/av 号。</p>
    </div>
    <label class="paper-check"><input type="checkbox" name="demo" value="1">
      <span>使用内置示例数据（无需 Cookie，先体验全部功能）</span></label>
    <div class="form-group">
      <label for="cookie">登录 Cookie（可选）</label>
      <textarea class="input-block" id="cookie" name="cookie"
                placeholder="SESSDATA=...; bili_jct=...; buvid3=...（不上传、不落盘；已保存则留空复用）"></textarea>
    </div>
    <div class="row">
      <div class="col sm-4"><div class="form-group"><label for="pages">抓取页数（每页20条）</label>
        <input class="input-block" type="text" id="pages" name="pages" value="3"></div></div>
      <div class="col sm-4"><div class="form-group"><label for="sub">含楼中楼</label>
        <select class="input-block" id="sub" name="sub"><option value="1" selected>是</option><option value="0">否</option></select></div></div>
      <div class="col sm-4"><div class="form-group"><label for="engine">情感引擎</label>
        <select class="input-block" id="engine" name="engine"><option value="llm">大模型（需填Key）</option><option value="rule">规则兜底</option></select></div></div>
    </div>
    <div class="collapsible">
      <input id="llm-toggle-analysis" type="checkbox">
      <label for="llm-toggle-analysis">大模型 API 设置（OpenAI 兼容；默认 DeepSeek）</label>
      <div class="collapsible-body">
        <div class="row">
          <div class="col sm-4"><div class="form-group"><label for="apikey">API Key</label>
            <input class="input-block" type="password" id="apikey" name="apikey" placeholder="sk-..."></div></div>
          <div class="col sm-4"><div class="form-group"><label for="base">Base URL</label>
            <input class="input-block" type="text" id="base" name="base" value="%s"></div></div>
          <div class="col sm-4"><div class="form-group"><label for="model">模型</label>
            <input class="input-block" type="text" id="model" name="model" value="%s"></div></div>
        </div>
      </div>
    </div>
    <button class="paper-btn btn-primary" type="submit">开始抓取并分析</button>
    <p class="text-muted yj-small">抓取+分析可能需要 10–90 秒。若提示风控(code=-352/-412)，说明 Cookie 失效或未登录。当前：%s</p>
  </form>
</section>''') % (
        esc(cfg.get("bvid", "")),
        esc(cfg.get("base", "https://openai.cuc.edu.cn/v1/chat/completions")),
        esc(cfg.get("model", "cuc/deepseek")), esc(mode_label()))


def _badge(label):
    cls = {"正面": "success", "中性": "muted", "负面": "danger"}.get(label, "secondary")
    return '<span class="badge %s">%s</span>' % (cls, esc(label))


def _stat_card(label, value, cls="secondary"):
    return ('<div class="col sm-3"><div class="card"><div class="card-body yj-center">'
            '<h2 class="text-%s">%s</h2><p class="text-muted">%s</p></div></div></div>'
            % (cls, esc(value), esc(label)))


def _weather(a):
    total = max(1, a.get("total", 0))
    neg = (a.get("overall") or {}).get("负面", 0) / total
    level = (a.get("risk") or {}).get("level", "低")
    if level == "高" or neg >= 0.4:
        return ("雷阵雨", "danger", "负面情绪集中，建议优先回应最尖锐的质疑。")
    if level == "中" or neg >= 0.2:
        return ("多云", "warning", "有零星负面云团，适合主动补充说明。")
    return ("晴", "success", "整体情绪稳定，可以把正向评论做成二次传播素材。")


def _donut_legend(o):
    return ('<div class="col sm-8"><h4>总体情绪</h4>'
            '<p>%s <b>%d</b>　%s <b>%d</b>　%s <b>%d</b></p>'
            '<p class="text-muted">正面占比 %.0f%%，负面占比 %.0f%%。</p>'
            '<div class="yj-actions"><a class="paper-btn btn-secondary" href="/export.csv">导出评论 CSV</a>'
            '<a class="paper-btn btn-secondary" href="/export.md">导出报告 Markdown</a></div></div>'
            % (_badge("正面"), o["正面"], _badge("中性"), o["中性"], _badge("负面"), o["负面"],
               (o["正面"] / max(1, sum(o.values()))) * 100,
               (o["负面"] / max(1, sum(o.values()))) * 100))


def dashboard_html():
    a = STATE.get("analysis")
    if not a:
        return ""
    stats = STATE.get("stats") or {}
    meta = STATE.get("meta") or {}
    o = a["overall"]
    ins = a["insights"]
    risk = a["risk"]
    weather, weather_cls, weather_text = _weather(a)
    kpis = ('<div class="row">' + _stat_card("有效评论", a["total"], "secondary")
            + _stat_card("正面", o["正面"], "success") + _stat_card("中性", o["中性"], "muted")
            + _stat_card("负面", o["负面"], "danger") + '</div>')
    recon = ('<p class="text-muted">数据对账：抓取总量 %d = 入库 %d + 去重 %d + 失败 %d %s'
             '（顶层 %d / 楼中楼 %d）</p>'
             % (stats["total"], stats["inserted"], stats["deduped"], stats["failed"],
                "✔ 通过" if stats["ok"] else "✘ 不一致", stats["top"], stats["sub"]))
    risk_cls = {"高": "danger", "中": "warning", "低": "success"}.get(risk["level"], "secondary")
    risk_html = ('<div class="alert alert-%s"><b>风险等级：%s</b>　%s</div>'
                 % (risk_cls, esc(risk["level"]), esc(risk["reason"])))
    themes = "".join('<li><b>%s</b>（%s 条）%s</li>' % (
        esc(t.get("theme", "")), esc(t.get("count", "")),
        ("　例：" + esc(str(t.get("evidence", ""))[:70])) if t.get("evidence") else "")
        for t in ins.get("themes", [])) or '<li class="text-muted">暂无</li>'
    sug = "".join("<li>%s</li>" % esc(x) for x in ins.get("suggestions", []))
    topics = "".join("<li>%s</li>" % esc(x) for x in ins.get("topics", []))
    replies = "".join('<div class="card yj-reply"><div class="card-body">'
                      '<p class="text-muted yj-small">评论：%s</p><p><b>建议回复：</b>%s</p></div></div>'
                      % (esc(str(r.get("comment", ""))[:90]), esc(str(r.get("reply", ""))))
                      for r in ins.get("replies", [])) or '<p class="text-muted">暂无</p>'
    negs = sorted([c for c in STATE["clean"] if c.get("sentiment") == "负面"],
                  key=lambda x: (-(x.get("intensity") or 0), -(x.get("like") or 0)))[:20]
    rows = "".join('<tr><td>%d</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>'
                   % (i, esc(c.get("user", ""))[:12], _badge(c.get("sentiment", "")),
                      esc("、".join(c.get("aspects") or [])), esc(c.get("intensity", "")),
                      esc(c.get("reason", "")[:40]), esc(c.get("text", "")[:90]))
                   for i, c in enumerate(negs, 1))
    neg_table = ('<div class="yj-scroll"><table class="table-hover table-alternating"><thead><tr>'
                 '<th>#</th><th>用户</th><th>情感</th><th>方面</th><th>强度</th><th>理由</th><th>评论</th>'
                 '</tr></thead><tbody>' + rows + '</tbody></table></div>') if rows else '<p class="text-muted">无负面评论。</p>'
    all_rows = "".join('<tr><td>%d</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>'
                       % (i, esc(c.get("user", ""))[:10], esc(c.get("time", ""))[:16],
                          _badge(c.get("sentiment", "中性")), esc("、".join(c.get("aspects") or [])),
                          esc(c.get("text", "")[:100]))
                       for i, c in enumerate(STATE["clean"][:300], 1))
    all_table = ('<div class="yj-scroll"><table class="table-hover table-alternating"><thead><tr>'
                 '<th>#</th><th>用户</th><th>时间</th><th>情感</th><th>方面</th><th>评论</th>'
                 '</tr></thead><tbody>' + all_rows + '</tbody></table></div>')
    eng = "大模型" if a.get("used_llm") else "规则兜底"
    if a.get("llm_error"):
        eng += "（大模型失败：%s）" % a["llm_error"]
    head_info = ('<p class="text-muted">视频：<b>%s</b>　UP主：%s　播放：%s　总评论：%s　分析引擎：%s</p>'
                 % (esc(meta.get("title", "")), esc(meta.get("owner", "")),
                    esc(meta.get("view", "")), esc(meta.get("reply", "")), esc(eng)))
    return ('''
<section class="paper yj-section">
  <h2>② 分析看板</h2>
  ''' + head_info + kpis + recon + '''
  <div class="row">
    <div class="col sm-4"><div class="yj-donut">%s</div></div>
    %s
  </div>
  <div class="row">
    <div class="col sm-8"><div class="card"><div class="card-body"><h3>评论区情绪天气</h3>
      <h2 class="text-%s">%s</h2><p>%s</p></div></div></div>
    <div class="col sm-4"><div class="card"><div class="card-body"><h3>风险预警</h3>%s</div></div></div>
  </div>
  <div class="row">
    <div class="col sm-12"><div class="card"><div class="card-body"><h3>方面级情感分布</h3>%s</div></div></div>
  </div>
  <div class="row">
    <div class="col sm-6"><div class="card"><div class="card-body"><h3>核心吐槽主题</h3><ul>%s</ul></div></div></div>
    <div class="col sm-6"><div class="card"><div class="card-body"><h3>行动建议</h3><ul>%s</ul>
      <h3>下期选题建议</h3><ul>%s</ul></div></div></div>
  </div>
  <div class="row"><div class="col sm-12"><div class="card"><div class="card-body"><h3>回复话术建议</h3>%s</div></div></div></div>
  <div class="row"><div class="col sm-12"><div class="card"><div class="card-body"><h3>负面评论 Top20</h3>%s</div></div></div></div>
  <div class="collapsible">
    <input id="all-comments-toggle" type="checkbox">
    <label for="all-comments-toggle">查看全部评论（前300条）</label>
    <div class="collapsible-body">%s</div>
  </div>
</section>''') % (svg_donut(o), _donut_legend(o), weather_cls, esc(weather), esc(weather_text),
                  risk_html, bars_html(a["aspects"]), themes, sug, topics, replies, neg_table, all_table)


def chat_html():
    qa = STATE.get("chat")
    block = ""
    if qa:
        block = ('<div class="card"><div class="card-body"><p class="text-muted">你问：%s</p>'
                 '<p class="yj-pre">%s</p></div></div>' % (esc(qa["q"]), esc(qa["a"])))
    return ('''
<section class="paper yj-section">
  <h2>③ 对话追问</h2>
  ''' + block + '''
  <form method="post" action="/chat">
    <div class="form-group"><label for="q">基于当前分析继续问</label>
      <input class="input-block" type="text" id="q" name="q"
             placeholder="例如：主要负面是什么？给我3条回复话术 / 下期选题建议"></div>
    <button class="paper-btn btn-secondary" type="submit">提问</button>
  </form>
  <p class="text-muted yj-small">已配置大模型则用大模型回答，否则用内置规则。</p>
</section>''')


def _hot_word_grid(words):
    cells = []
    for w in words[:12]:
        cells.append('''
<div class="col sm-3"><div class="card yj-word-card"><div class="card-body">
  <p class="yj-kicker">NO.%02d</p>
  <h4>%s</h4>
  <p class="text-muted yj-small">热度 %s</p>
  <form method="post" action="/hotspot">
    <input type="hidden" name="keyword" value="%s">
    <button class="paper-btn btn-small btn-secondary" type="submit">追踪</button>
  </form>
</div></div></div>''' % (w["rank"], esc(w["keyword"]), fmt_num(w["heat"]), esc(w["keyword"])))
    return '<div class="row">' + "".join(cells) + '</div>'


def _hot_form():
    c = STATE.get("hot_cfg") or {}
    return ('''
<section class="paper yj-section">
  <h2>热点搜索</h2>
  <p class="text-muted">输入明星、事件或关键词，看看 B站上的热度、最热视频和时间线。</p>
  <form method="post" action="/hotspot">
    <div class="form-group"><label for="keyword">明星 / 事件 / 关键词</label>
      <input class="input-block" type="text" id="keyword" name="keyword"
             placeholder="例如：周杰伦、某场发布会、毕业季" value="%s"></div>
    <div class="row">
      <div class="col sm-3"><div class="form-group"><label for="begin">开始日期</label>
        <input class="input-block" type="date" id="begin" name="begin" value="%s"></div></div>
      <div class="col sm-3"><div class="form-group"><label for="end">结束日期</label>
        <input class="input-block" type="date" id="end" name="end" value="%s"></div></div>
      <div class="col sm-3"><div class="form-group"><label for="hot-pages">搜索页数</label>
        <input class="input-block" type="text" id="hot-pages" name="pages" value="%s"></div></div>
      <div class="col sm-3"><div class="form-group"><label for="order">排序</label>
        <select class="input-block" id="order" name="order">
          <option value="click">按播放热度</option><option value="pubdate">按最新发布</option>
          <option value="dm">按弹幕</option><option value="stow">按收藏</option>
        </select></div></div>
    </div>
    <label class="paper-check"><input type="checkbox" name="demo" value="1">
      <span>使用演示数据（不访问 B站，适合离线展示）</span></label>
    <div class="collapsible">
      <input id="hot-cookie-toggle" type="checkbox">
      <label for="hot-cookie-toggle">搜索 Cookie（可选，遇到风控时使用）</label>
      <div class="collapsible-body"><div class="form-group">
        <label for="hot-cookie">B站 Cookie（不上传、不落盘；已保存可留空）</label>
        <textarea class="input-block" id="hot-cookie" name="cookie"
                  placeholder="SESSDATA=...; bili_jct=...; buvid3=..."></textarea>
      </div></div>
    </div>
    <button class="paper-btn btn-primary" type="submit">搜索并生成热点战报</button>
  </form>
</section>''') % (esc(c.get("keyword", "")), esc(c.get("begin", "")), esc(c.get("end", "")),
                    esc(c.get("pages", "2")))


def _cover(v, label="B站视频封面"):
    if v.get("pic"):
        return '<img class="yj-cover" src="%s" alt="%s" referrerpolicy="no-referrer">' % (
            esc(v["pic"]), esc(label))
    return '<div class="yj-cover-ph">%s<br><span class="yj-small">演示数据 · 无远程封面</span></div>' % esc(label)


def _analyze_button(v, source):
    demo = '1' if source == "demo" else '0'
    return ('<form method="post" action="/analyze"><input type="hidden" name="bvid" value="%s">'
            '<input type="hidden" name="demo" value="%s">'
            '<button class="paper-btn btn-primary" type="submit">分析这条视频的评论</button></form>'
            % (esc(v.get("bvid", "")), demo))


def _sparkline(values):
    if not values:
        return ""
    w, h = 520, 84
    pad = 8
    mx = max(values) or 1
    mn = min(values)
    span = max(1, mx - mn)
    pts = []
    for i, v in enumerate(values):
        x = pad + i * (w - pad * 2) / max(1, len(values) - 1)
        y = h - pad - (v - mn) / span * (h - pad * 2)
        pts.append("%.1f,%.1f" % (x, y))
    return ('<svg class="yj-spark" viewBox="0 0 %d %d" preserveAspectRatio="none">'
            '<polyline fill="none" stroke="#0b74d5" stroke-width="3" points="%s"/>'
            '<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="#d7cec0" stroke-width="1"/>'
            '</svg>' % (w, h, " ".join(pts), pad, h - pad, w - pad, h - pad))


def _hot_result_html(h):
    s = h["stats"]
    top = s.get("top_video")
    source = "B站实时搜索" if h.get("source") == "live" else "演示数据"
    notice = alert_box(h.get("notice", ""), "warn") if h.get("notice") else ""
    kpis = ('<div class="row">' + _stat_card("相关视频", s["count"], "secondary")
            + _stat_card("总播放", fmt_num(s["total_play"]), "success")
            + _stat_card("平均热度", "%d/100" % s["avg_heat"], "warning")
            + _stat_card("最热UP主", s["top_author"], "danger") + '</div>')
    trend_vals = [int(x.get("heat") or 0) for x in h.get("trend", [])]
    if len(trend_vals) > 1:
        trend_html = ('<div class="card"><div class="card-body"><h3>本地热度趋势</h3>'
                      + _sparkline(trend_vals)
                      + '<p class="text-muted yj-small">每次实时搜索会写一条本地快照；趋势只代表你本机查询过的时点。</p>'
                      '</div></div>')
    else:
        trend_html = ('<div class="card"><div class="card-body"><h3>本地热度趋势</h3>'
                      '<p class="text-muted">再搜索一次同一关键词，就会出现本地热度曲线。</p></div></div>')
    top_html = ""
    if top:
        top_html = ('''
<div class="card yj-top-video"><div class="card-body">
  <span class="badge primary">最热视频</span>
  <div class="row">
    <div class="col sm-5">%s</div>
    <div class="col sm-7">
      <h2>%s</h2>
      <p class="text-muted">%s　·　%s　·　播放 %s　·　点赞 %s</p>
      <div class="yj-heat"><div class="progress"><div class="bar" style="width:%d%%"></div></div>
        <p class="yj-small">热度 %d/100 · %s</p></div>
      <div class="yj-actions">%s<a class="paper-btn btn-secondary" href="%s" target="_blank" rel="noopener">打开B站</a></div>
    </div>
  </div>
</div></div>''' % (_cover(top, "最热视频封面"), esc(top["title"]), esc(top["author"]),
                   esc(top["pub_date"]), fmt_num(top["play"]), fmt_num(top["like"]),
                   top["heat"], top["heat"], top["heat_level"], _analyze_button(top, h.get("source")),
                   esc(top["url"])))
    rows = "".join('<tr><td>%d</td><td><a href="%s" target="_blank" rel="noopener">%s</a></td>'
                   '<td>%s</td><td>%s</td><td>%s</td><td><span class="badge %s">%d · %s</span></td></tr>'
                   % (i, esc(v["url"]), esc(v["title"]), esc(v["author"]), fmt_num(v["play"]),
                      esc(v["pub_date"]), "danger" if v["heat"] >= 80 else "secondary",
                      v["heat"], esc(v["heat_level"]))
                   for i, v in enumerate(h["videos"][:10], 1))
    videos_table = ('<div class="yj-scroll"><table class="table-hover table-alternating"><thead><tr>'
                    '<th>#</th><th>视频</th><th>UP主</th><th>播放</th><th>日期</th><th>热度</th>'
                    '</tr></thead><tbody>' + rows + '</tbody></table></div>')
    author_rows = "".join('<tr><td>%d</td><td>%s</td><td>%d</td><td>%s</td><td>%d</td></tr>'
                          % (i, esc(a["author"]), a["count"], fmt_num(a["play"]), a["heat"])
                          for i, a in enumerate(h["authors"][:8], 1))
    authors_table = ('<div class="yj-scroll"><table class="table-hover table-alternating"><thead><tr>'
                     '<th>#</th><th>UP主</th><th>视频数</th><th>总播放</th><th>热度合计</th>'
                     '</tr></thead><tbody>' + author_rows + '</tbody></table></div>')
    timeline = "".join('<div class="card"><div class="card-body"><h4>%s</h4>'
                       '<p class="text-muted yj-small">%d 条相关视频，最高热度 %d</p><ul>%s</ul>'
                       '</div></div>' % (esc(d["date"]), d["count"],
                                          d["items"][0]["heat"] if d["items"] else 0,
                                          "".join('<li><a href="%s" target="_blank" rel="noopener">%s</a>'
                                                  '　<span class="text-muted">%s · 热度 %d</span></li>'
                                                  % (esc(x["url"]), esc(x["title"]), esc(x["author"]), x["heat"])
                                                  for x in d["items"]))
                       for d in h["timeline"])
    pick = STATE.get("hot_pick")
    pick_html = ""
    if pick:
        pick_html = ('<div class="card"><div class="card-body"><span class="badge warning">热点盲盒</span>'
                     '<h3>%s</h3><p class="text-muted">%s · 播放 %s · 热度 %d/100</p>'
                     '<div class="yj-actions">%s<a class="paper-btn btn-secondary" href="%s" target="_blank" rel="noopener">打开B站</a></div>'
                     '</div></div>' % (esc(pick["title"]), esc(pick["author"]), fmt_num(pick["play"]),
                                        pick["heat"], _analyze_button(pick, h.get("source")), esc(pick["url"])))
    return ('''
<section class="paper yj-section">
  <h2>热点结果 · %s</h2>
  <p class="text-muted">来源：%s　·　时间范围：%s 至 %s　·　生成于 %s</p>
  ''' + notice + kpis + '''
  <div class="row"><div class="col sm-8">%s</div><div class="col sm-4">%s</div></div>
  <div class="row"><div class="col sm-8"><div class="card"><div class="card-body"><h3>热门视频 Top10</h3>%s</div></div></div>
    <div class="col sm-4"><div class="card"><div class="card-body"><h3>UP主擂台</h3>%s</div></div></div></div>
  <div class="row"><div class="col sm-8"><div class="card"><div class="card-body"><h3>事件时间线</h3>%s</div></div></div>
    <div class="col sm-4"><div class="card"><div class="card-body"><h3>热点盲盒</h3>%s
      <form method="post" action="/hotspot/random"><button class="paper-btn btn-warning" type="submit">再开一个</button></form>
      <p class="text-muted yj-small">随机抽一条当前结果里的视频，看看会不会挖到宝。</p>
    </div></div></div></div>
  <div class="yj-actions"><a class="paper-btn btn-secondary" href="/export.hot.md">导出热点战报 Markdown</a></div>
</section>''') % (esc(h["keyword"]), esc(source), esc(h.get("begin") or "不限"),
                  esc(h.get("end") or "不限"), esc(h.get("generated_at", "")),
                  top_html, trend_html, videos_table, authors_table, timeline, pick_html)


def hotspot_html():
    st = STATE.get("hot_status", "")
    kind = STATE.get("hot_status_kind", "ok")
    h = STATE.get("hot")
    words = hot_words(12)
    body = ('<section class="paper yj-section"><h2>热点雷达</h2>'
            '<p class="text-muted">B站当前热词，点“追踪”即可查看热度、最热视频和时间线。</p>'
            + _hot_word_grid(words) + '</section>' + _hot_form())
    if h:
        body += _hot_result_html(h)
    return alert_box(st, kind) + body


def settings_html():
    return ('''
<section class="paper yj-section">
  <h2>数据与隐私</h2>
  <div class="row">
    <div class="col sm-6"><div class="card"><div class="card-body">
      <h3>本地优先</h3>
      <ul><li>评论、热点快照写入本机 SQLite：<code>yujian.db</code>。</li>
      <li>Cookie、API Key 只驻留内存，不写日志、不上传。</li>
      <li>没有 API Key 时自动使用规则情感分析。</li></ul>
    </div></div></div>
    <div class="col sm-6"><div class="card"><div class="card-body">
      <h3>B站热点数据</h3>
      <ul><li>热搜词来自 B站公开热词接口。</li>
      <li>关键词/时间窗使用 WBI 搜索；高频可能触发风控。</li>
      <li>热点趋势只来自本机历次查询快照，不是B站历史数据。</li></ul>
    </div></div></div>
  </div>
  <h3>PaperCSS</h3>
  <p class="text-muted">本页面组件使用 PaperCSS 官方发布版（ISC License）本地内嵌；图表为数据可视化，不是通用 UI 组件。</p>
</section>''')


def render_page():
    active = STATE.get("active_tab", "insight")
    checked = lambda tab: " checked" if active == tab else ""
    return "".join([
        HEAD, header_html(), '<main class="container">',
        '<div class="row flex-spaces tabs yj-tabs">',
        '<input id="tab1" type="radio" name="tabs"%s><label for="tab1">评论洞察</label>' % checked("insight"),
        '<input id="tab2" type="radio" name="tabs"%s><label for="tab2">热点百宝箱</label>' % checked("hotspot"),
        '<input id="tab3" type="radio" name="tabs"%s><label for="tab3">数据与隐私</label>' % checked("settings"),
        '<div class="content" id="content1">', form_html(), dashboard_html(), chat_html(), '</div>',
        '<div class="content" id="content2">', hotspot_html(), '</div>',
        '<div class="content" id="content3">', settings_html(), '</div>',
        '</div></main>', FOOTER,
    ])


# ---------------- 对话 ----------------
def context_text():
    a = STATE.get("analysis")
    if not a:
        return ""
    o = a["overall"]
    ins = a["insights"]
    lines = ["评论总数 %d，正面 %d，中性 %d，负面 %d。" % (a["total"], o["正面"], o["中性"], o["负面"]),
             "风险 %s：%s" % (a["risk"]["level"], a["risk"]["reason"])]
    for k in ALLOWED:
        d = a["aspects"].get(k)
        if d and d["total"]:
            lines.append("%s：正%d 中%d 负%d，负面占比%.0f%%。" % (
                k, d["正面"], d["中性"], d["负面"], d["neg_ratio"] * 100))
    lines.append("吐槽主题：" + "；".join(str(t.get("theme")) for t in ins.get("themes", [])))
    lines.append("建议：" + "；".join(map(str, ins.get("suggestions", []))))
    lines.append("选题：" + "；".join(map(str, ins.get("topics", []))))
    return "\n".join(lines)


def rule_answer(q):
    a = STATE.get("analysis")
    if not a:
        return "请先在【① 抓取配置】里抓取一个视频的评论。"
    ins = a["insights"]
    if any(k in q for k in ["风险", "预警", "危机", "扩散"]):
        return a["risk"]["reason"] + "\n建议优先处理负面最集中的方面，并在评论区置顶回应。"
    if any(k in q for k in ["负面", "吐槽", "问题", "差评", "不满", "缺点"]):
        th = ins.get("themes", [])
        if not th:
            return "当前负面占比较低，暂未形成集中吐槽。"
        return "主要负面：" + "\n".join("· %s（%s 条）%s" % (t.get("theme"), t.get("count"), t.get("evidence", ""))
                                     for t in th[:4])
    if any(k in q for k in ["回复", "话术", "怎么回", "回应"]):
        rs = ins.get("replies", [])
        if not rs:
            return "暂无可生成的回复话术。"
        return "\n\n".join("评论：%s\n回复：%s" % (r.get("comment"), r.get("reply")) for r in rs[:3])
    if any(k in q for k in ["选题", "建议", "下一期", "改进", "怎么办", "怎么做"]):
        return "行动建议：\n" + "\n".join("· " + str(x) for x in ins.get("suggestions", [])) + \
               "\n下期选题：\n" + "\n".join("· " + str(x) for x in ins.get("topics", []))
    if any(k in q for k in ["正面", "优点", "好评", "亮点"]):
        pos = [k for k in ALLOWED if a["aspects"].get(k) and a["aspects"][k]["total"] >= 2
               and a["aspects"][k]["pos_ratio"] >= 0.5]
        return ("正面口碑较好：" + "、".join(pos) + "。可围绕这些优势做延伸与二次传播。") if pos else "正面反馈较分散。"
    o = a["overall"]
    return ("整体：%d 条评论，正面 %d、中性 %d、负面 %d，风险「%s」。%s"
            % (a["total"], o["正面"], o["中性"], o["负面"], a["risk"]["level"], a["risk"]["reason"]))


def chat_answer(q):
    cfg = STATE.get("cfg") or {}
    if llm_key(cfg):
        sys_prompt = ("你是「舆见」舆情分析助手，服务内容创作者。依据给定的评论分析数据，用简洁可执行的中文回答，"
                      "先结论后理由，最多5条要点。\n\n分析数据：\n" + context_text())
        ans = llm_chat([{"role": "system", "content": sys_prompt},
                        {"role": "user", "content": q}], cfg)
        if ans:
            return ans
    return rule_answer(q)


# ---------------- 主流程 ----------------
def run_pipeline(form):
    get = lambda k, d="": (form.get(k, [d])[0] or d)
    STATE["active_tab"] = "insight"
    STATE["empty_state"] = False
    STATE["scope_note"] = ""
    STATE["trace"] = []
    add_trace("trace", "Reason", "ok", "识别输入类型，确定评论采集、清洗与规则统计范围")
    cfg = {
        "bvid": get("bvid"), "cookie": get("cookie"),
        "apikey": get("apikey"), "base": get("base"), "model": get("model"),
        "engine": get("engine", "llm"),
    }
    prev = STATE.get("cfg") or {}
    if cfg["apikey"]:
        cfg["key"] = cfg["apikey"]
    else:
        cfg["key"] = prev.get("key", "")
    if not cfg.get("cookie"):
        cfg["cookie"] = prev.get("cookie", "")
    with LOCK:
        STATE["cfg"] = {k: cfg.get(k) for k in ["bvid", "cookie", "base", "model", "key", "engine"]}

    pages = 3
    try:
        pages = max(1, min(20, int(get("pages", "3"))))
    except Exception:
        pass
    include_sub = get("sub", "1") == "1"
    demo = get("demo", "0") == "1"

    scope_note = ""
    if demo:
        raw = [{"platform": "示例", "text": t, "time": "", "user": "示例用户",
                "like": 0, "rpid": "", "is_sub": False} for t in SAMPLE]
        info = {"aid": "", "bvid": "DEMO", "title": "内置示例数据（无需登录）",
                "owner": "舆见演示", "view": 0, "reply": len(raw)}
        pages_done = 0
        add_trace("trace", "Act-Collect", "ok", "使用内置演示样本 %d 条，避免公网网络波动" % len(raw))
    else:
        bvid = extract_bvid(cfg["bvid"], cfg["cookie"])
        if not bvid:
            add_trace("trace", "Observe-Error", "err", "未识别到 BV 号或链接，停止采集")
            STATE["status"] = "未识别到 B站视频/动态链接或 BV 号，请检查输入。"
            STATE["status_kind"] = "err"
            STATE["analysis"] = None
            return
        try:
            raw, info, pages_done, scope_note = fetch_comments_with_scope(
                bvid, cfg["cookie"], pages, include_sub)
            add_trace("trace", "Act-Collect", "ok",
                      "完成公开评论采集：%d 条，页码 %d，%s" % (
                          len(raw), pages_done, scope_note or "Cookie 范围正常"))
        except Exception as e:
            add_trace("trace", "Observe-Error", "err", "采集失败，停止并提示：%s" % str(e)[:100])
            STATE["status"] = str(e)
            STATE["status_kind"] = "err"
            STATE["analysis"] = None
            STATE["stats"] = None
            return

    if not raw:
        add_trace("trace", "Observe-Empty", "warn", "0 条可见评论：进入空态，不生成结论")
        STATE["status"] = "空态：该视频当前没有可见评论（0 条），未生成分析结论；可换视频或配置 Cookie 后重试。"
        STATE["status_kind"] = "warn"
        STATE["analysis"] = None
        STATE["stats"] = None
        STATE["empty_state"] = True
        STATE["scope_note"] = scope_note
        return

    clean, stats = clean_and_dedup(raw)
    add_trace("trace", "Observe-Clean", "ok",
              "对账：抓取 %d = 入库 %d + 去重 %d + 失败 %d" % (
                  stats["total"], stats["inserted"], stats["deduped"], stats["failed"]))
    if not clean:
        add_trace("trace", "Observe-Empty", "warn", "清洗后无有效评论：进入空态，不生成结论")
        STATE["status"] = "空态：抓取到 %d 条，但清洗后无有效评论，未生成分析结论；可换视频或检查评论内容。" % len(raw)
        STATE["status_kind"] = "warn"
        STATE["analysis"] = None
        STATE["empty_state"] = True
        STATE["scope_note"] = scope_note
        return

    analysis = analyze(clean, cfg)
    save_to_db(clean, stats, info)
    if analysis["used_llm"]:
        eng = "大模型"
        kind = "ok"
    elif analysis.get("llm_error"):
        eng = "规则兜底（大模型失败：%s）" % analysis["llm_error"]
        kind = "warn"
    elif cfg.get("engine") != "rule" and not llm_key(cfg):
        eng = "规则兜底（未配置大模型 Key，可在下方展开填写）"
        kind = "warn"
    else:
        eng = "规则兜底"
        kind = "ok"

    add_trace("trace", "Answer", kind, "分析完成：入库 %d 条，引擎 %s" % (stats["inserted"], eng))
    if scope_note and kind == "ok":
        kind = "warn"
    quality_note = ""
    if len(clean) < 5:
        quality_note = "低样本（%d 条）：结论仅作初步参考，不应当作稳定结论。" % len(clean)
        if kind == "ok":
            kind = "warn"

    with LOCK:
        STATE["raw"] = raw
        STATE["clean"] = clean
        STATE["stats"] = stats
        STATE["analysis"] = analysis
        STATE["meta"] = info
        STATE["chat"] = None
        STATE["scope_note"] = scope_note
        STATE["empty_state"] = False
        prefix = "｜".join(x for x in (scope_note, quality_note) if x)
        STATE["status"] = (("抓取完成：%s（%s）｜页码 %d｜抓取 %d 条 = 入库 %d + 去重 %d + 失败 %d｜分析引擎：%s"
                           % (info.get("title", ""), info.get("bvid", ""), pages_done,
                              stats["total"], stats["inserted"], stats["deduped"], stats["failed"], eng))
                          + (("｜" + prefix) if prefix else ""))
        STATE["status_kind"] = kind


# ---------------- 导出 ----------------
def csv_bytes():
    lines = ["序号,用户,时间,点赞,来源,评论内容,情感,强度,方面,理由"]
    def esc(x):
        return '"' + str(x).replace('"', '""') + '"'
    for i, c in enumerate(STATE.get("clean") or [], 1):
        lines.append(",".join([
            str(i), esc(c.get("user", "")), esc(c.get("time", "")), str(c.get("like", 0)),
            esc(c.get("platform", "")), esc(c.get("text", "")), esc(c.get("sentiment", "")),
            str(c.get("intensity", "")), esc("、".join(c.get("aspects") or [])), esc(c.get("reason", "")),
        ]))
    return ("\n".join(lines)).encode("utf-8-sig")


def report_md():
    a = STATE.get("analysis")
    if not a:
        return "暂无数据。".encode("utf-8")
    meta = STATE.get("meta") or {}
    stats = STATE.get("stats") or {}
    o = a["overall"]
    ins = a["insights"]
    L = []
    L.append("# 舆情分析报告 · %s\n" % meta.get("title", ""))
    L.append("- 视频：%s（%s）" % (meta.get("title", ""), meta.get("bvid", "")))
    L.append("- UP主：%s　播放：%s　总评论：%s" % (meta.get("owner", ""), meta.get("view", ""), meta.get("reply", "")))
    L.append("- 生成时间：%s" % now())
    L.append("- 分析引擎：%s\n" % ("大模型" if a.get("used_llm") else "规则兜底"))
    L.append("## 一、数据对账")
    L.append("抓取总量 %d = 入库 %d + 去重 %d + 失败 %d（%s）；顶层 %d，楼中楼 %d。\n"
             % (stats.get("total", 0), stats.get("inserted", 0), stats.get("deduped", 0),
                stats.get("failed", 0), "通过" if stats.get("ok") else "不一致",
                stats.get("top", 0), stats.get("sub", 0)))
    L.append("## 二、总体情感")
    L.append("正面 %d，中性 %d，负面 %d，共 %d 条。\n" % (o["正面"], o["中性"], o["负面"], a["total"]))
    L.append("## 三、方面级情感")
    L.append("| 方面 | 正面 | 中性 | 负面 | 负面占比 |")
    L.append("|---|---|---|---|---|")
    for k in ALLOWED:
        d = a["aspects"].get(k)
        if d and d["total"]:
            L.append("| %s | %d | %d | %d | %.0f%% |" % (k, d["正面"], d["中性"], d["负面"], d["neg_ratio"] * 100))
    L.append("")
    L.append("## 四、风险预警")
    L.append("**%s**：%s\n" % (a["risk"]["level"], a["risk"]["reason"]))
    L.append("## 五、核心吐槽主题")
    for t in ins.get("themes", []):
        L.append("- **%s**（%s 条）：%s" % (t.get("theme"), t.get("count"), t.get("evidence", "")))
    L.append("")
    L.append("## 六、行动建议")
    for x in ins.get("suggestions", []):
        L.append("- " + str(x))
    L.append("")
    L.append("## 七、下期选题")
    for x in ins.get("topics", []):
        L.append("- " + str(x))
    L.append("")
    L.append("## 八、回复话术建议")
    for r in ins.get("replies", []):
        L.append("- 评论：%s" % r.get("comment"))
        L.append("  - 建议回复：%s" % r.get("reply"))
    L.append("")
    L.append("## 九、负面评论 Top20")
    L.append("| 用户 | 情感 | 方面 | 强度 | 评论 |")
    L.append("|---|---|---|---|---|")
    negs = sorted([c for c in STATE.get("clean") or [] if c.get("sentiment") == "负面"],
                  key=lambda x: (-(x.get("intensity") or 0), -(x.get("like") or 0)))[:20]
    for c in negs:
        L.append("| %s | %s | %s | %s | %s |" % (c.get("user", ""), c.get("sentiment", ""),
                                                 "、".join(c.get("aspects") or []), c.get("intensity", ""),
                                                 str(c.get("text", "")).replace("|", "｜")[:80]))
    return ("\n".join(L)).encode("utf-8")


def public_state():
    cfg = STATE.get("cfg") or {}
    return {
        "ok": True,
        "status": STATE.get("status") or "",
        "status_kind": STATE.get("status_kind") or "ok",
        "empty_state": bool(STATE.get("empty_state")),
        "scope_note": STATE.get("scope_note") or "",
        "analysis": STATE.get("analysis"),
        "stats": STATE.get("stats"),
        "comments": (STATE.get("clean") or [])[:80],
        "meta": STATE.get("meta") or {},
        "chat": STATE.get("chat"),
        "hot": STATE.get("hot"),
        "hot_status": STATE.get("hot_status") or "",
        "hot_status_kind": STATE.get("hot_status_kind") or "ok",
        "hot_pick": STATE.get("hot_pick"),
        "trace": STATE.get("trace") or [],
        "hot_trace": STATE.get("hot_trace") or [],
        "cfg": {
            "bvid": cfg.get("bvid") or "",
            "base": cfg.get("base") or "",
            "model": cfg.get("model") or "",
            "engine": cfg.get("engine") or "llm",
            "has_key": bool(llm_key(cfg)),
            "has_cookie": bool(cfg.get("cookie")),
        },
        "server_time": now(),
    }


def form_from_payload(payload):
    form = {}
    for key, value in (payload or {}).items():
        if isinstance(value, bool):
            form[key] = ["1" if value else "0"]
        elif isinstance(value, list):
            form[key] = [str(v) for v in value]
        elif value is None:
            form[key] = [""]
        else:
            form[key] = [str(value)]
    return form


def read_static_file(path):
    rel = path.lstrip("/") or "index.html"
    base = os.path.realpath(DIST_DIR)
    full = os.path.realpath(os.path.join(base, rel))
    if not (full == base or full.startswith(base + os.sep)):
        return None
    if not os.path.isfile(full):
        return None
    with open(full, "rb") as f:
        data = f.read()
    mime = mimetypes.guess_type(full)[0] or "application/octet-stream"
    if mime.startswith("text/") or mime in ("application/javascript", "application/json"):
        mime += "; charset=utf-8"
    return data, mime


def safe_export(producer):
    """Run an export producer without letting disk/encoding errors break the server."""
    try:
        return producer(), None
    except Exception as exc:
        return None, "导出失败：%s。页面数据仍在，可重试。" % exc


class AppServer(ThreadingHTTPServer):
    daemon_threads = True
    if os.name == "nt":
        allow_reuse_address = False
    else:
        allow_reuse_address = True


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def _send(self, code, body, ctype="text/html; charset=utf-8", extra=None):
        data = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Access-Control-Allow-Origin", "*")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        try:
            self.wfile.write(data)
        except Exception:
            pass

    def _json(self, obj, code=200):
        self._send(code, json.dumps(obj, ensure_ascii=False, default=str),
                   "application/json; charset=utf-8")

    def _export(self, producer, ctype, filename):
        body, error = safe_export(producer)
        if error:
            self._send(500, error, "text/plain; charset=utf-8")
            return
        self._send(200, body, ctype, {"Content-Disposition": 'attachment; filename="%s"' % filename})

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.end_headers()

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = urllib.parse.unquote(parsed.path)
        if path == "/api/health":
            self._json({"ok": True, "time": now()})
            return
        if path == "/api/state":
            self._json(public_state())
            return
        if path == "/api/hot/words":
            self._json({"ok": True, "words": hot_words(12), "time": now()})
            return
        if path == "/export.csv":
            self._export(csv_bytes, "text/csv; charset=utf-8", "yujian_comments.csv")
            return
        if path == "/export.md":
            self._export(report_md, "text/markdown; charset=utf-8", "yujian_report.md")
            return
        if path == "/export.hot.md":
            self._export(hotspot_markdown, "text/markdown; charset=utf-8", "yujian_hotspot.md")
            return
        if path == "/api/hotspot":
            self._json(STATE.get("hot") or {})
            return
        if path == "/classic":
            self._send(200, render_page())
            return
        if path in ("/", "/index.html", "/app", "/app/"):
            static = read_static_file("index.html")
            if static:
                self._send(200, static[0], static[1])
            else:
                self._send(200, render_page())
            return
        if path.startswith("/assets/") or path in ("/favicon.svg", "/favicon.ico", "/manifest.webmanifest"):
            static = read_static_file(path)
            if static:
                self._send(200, static[0], static[1])
            elif path == "/favicon.ico":
                self._send(204, b"", "image/x-icon")
            else:
                self._send(404, "Not Found", "text/plain; charset=utf-8")
            return
        if os.path.isdir(DIST_DIR) and not path.startswith("/api/"):
            static = read_static_file("index.html")
            if static:
                self._send(200, static[0], static[1])
                return
        self._send(404, "Not Found", "text/plain; charset=utf-8")

    def do_POST(self):
        path = urllib.parse.urlparse(self.path).path
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except Exception:
            length = 0
        raw = self.rfile.read(length).decode("utf-8", "ignore") if length else ""
        form = urllib.parse.parse_qs(raw, keep_blank_values=True)
        if path.startswith("/api/"):
            payload = {}
            if raw.strip().startswith("{"):
                try:
                    payload = json.loads(raw)
                except Exception as e:
                    self._json({"ok": False, "error": "JSON 格式错误：%s" % e}, 400)
                    return
            elif raw:
                payload = {k: v[0] if len(v) == 1 else v for k, v in form.items()}
            if path == "/api/analyze":
                try:
                    run_pipeline(form_from_payload(payload))
                except Exception as e:
                    with LOCK:
                        STATE["status"] = "处理失败：%s" % e
                        STATE["status_kind"] = "err"
                self._json(public_state())
                return
            if path == "/api/hotspot":
                try:
                    run_hotspot(form_from_payload(payload))
                except Exception as e:
                    with LOCK:
                        STATE["hot_status"] = "热点搜索失败：%s" % e
                        STATE["hot_status_kind"] = "err"
                self._json(public_state())
                return
            if path == "/api/hotspot/random":
                random_hot_pick()
                self._json(public_state())
                return
            if path == "/api/chat":
                q = str(payload.get("q") or "").strip()
                answer = chat_answer(q) if q else ""
                with LOCK:
                    STATE["chat"] = {"q": q, "a": answer} if q else None
                self._json({"ok": True, "question": q, "answer": answer})
                return
            if path == "/api/config":
                cfg = STATE.get("cfg") or {}
                for key in ("base", "model", "engine"):
                    if key in payload:
                        cfg[key] = str(payload.get(key) or "")
                if payload.get("apikey"):
                    cfg["key"] = str(payload["apikey"]).strip()
                if payload.get("cookie"):
                    cfg["cookie"] = str(payload["cookie"]).strip()
                with LOCK:
                    STATE["cfg"] = cfg
                self._json({"ok": True, "cfg": public_state()["cfg"]})
                return
            self._json({"ok": False, "error": "Not Found"}, 404)
            return
        if path == "/analyze":
            try:
                run_pipeline(form)
            except Exception as e:
                STATE["status"] = "处理失败：%s" % e
                STATE["status_kind"] = "err"
            self._send(303, b"", "text/plain", {"Location": "/"})
        elif path == "/hotspot":
            try:
                run_hotspot(form)
            except Exception as e:
                with LOCK:
                    STATE["hot_status"] = "热点搜索失败：%s" % e
                    STATE["hot_status_kind"] = "err"
                    STATE["active_tab"] = "hotspot"
            self._send(303, b"", "text/plain", {"Location": "/"})
        elif path == "/hotspot/random":
            random_hot_pick()
            self._send(303, b"", "text/plain", {"Location": "/"})
        elif path == "/chat":
            q = (form.get("q", [""])[0] or "").strip()
            if q:
                STATE["chat"] = {"q": q, "a": chat_answer(q)}
            STATE["active_tab"] = "insight"
            self._send(200, render_page())
        else:
            self._send(404, "Not Found", "text/plain; charset=utf-8")


def main():
    srv = None
    port = PORT
    for p in range(PORT, PORT + 11):
        try:
            srv = AppServer((HOST, p), Handler)
            port = p
            break
        except OSError:
            continue
    if srv is None:
        print("启动失败：端口 %d-%d 都被占用。" % (PORT, PORT + 10))
        try:
            input("请关闭占用端口的程序后重试，按回车退出...")
        except Exception:
            pass
        return
    url = "http://127.0.0.1:%d" % port
    print("舆见 已启动：" + url)
    print("关闭本窗口即停止服务。")
    if os.environ.get("YUJIAN_NO_BROWSER") != "1":
        try:
            t = threading.Timer(1.5, lambda: webbrowser.open(url))
            t.daemon = True
            t.start()
        except Exception:
            pass
    srv.serve_forever()


if __name__ == "__main__":
    main()
