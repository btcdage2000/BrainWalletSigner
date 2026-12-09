# -*- coding: utf-8 -*-
"""
-------------------------------------------------
Project:   Brain Wallet Signer (Ultimate Edition)
Author:    @BTCDage
Nostr:     npub17ahz4xa3hvkvvhh4wguzzqknp8p7l5nyzzqc3z53uq538r5qgn0q40z7pw
License:   MIT License
Source:    https://github.com/btcdage2000/BrainWalletSigner
-------------------------------------------------
"""

import ctypes
import os
import hashlib, base58, qrcode, re, time
from datetime import datetime, timezone
import tkinter as tk
from tkinter import ttk, messagebox
from PIL import ImageTk, Image
from ecdsa import SigningKey, SECP256k1, util
from decimal import Decimal
qr_win_ref = None

def sha256(x):
    return hashlib.sha256(x).digest()

def hash256(x):
    return sha256(sha256(x))

def ripemd160(x):
    return hashlib.new('ripemd160', x).digest()

def little(n, l):
    return n.to_bytes(l, 'little')

def secure_erase(buf):
    if buf is None:
        return
    try:
        if isinstance(buf, bytearray):
            ptr = (ctypes.c_char * len(buf)).from_buffer(buf)
            ctypes.memset(ptr, 0, len(buf))
    except Exception as e:
        print(f'Secure erase failed: {e}')

def varint(i):
    if i < 253:
        return bytes([i])
    elif i <= 65535:
        return b'\xfd' + little(i, 2)
    elif i <= 4294967295:
        return b'\xfe' + little(i, 4)
    else:
        return b'\xff' + little(i, 8)

def encode_script_num(n):
    if n == 0:
        return b''
    res = bytearray()
    neg = n < 0
    abs_v = abs(n)
    while abs_v > 0:
        res.append(abs_v & 255)
        abs_v >>= 8
    if res[-1] & 128:
        res.append(128 if neg else 0)
    elif neg:
        res[-1] |= 128
    return bytes(res)

def script_push_data(data):
    l = len(data)
    if l < 76:
        return bytes([l]) + data
    elif l < 255:
        return b'L' + bytes([l]) + data
    else:
        return b'M' + little(l, 2) + data

def btc_to_sat(b_str):
    try:
        return int(Decimal(str(b_str).strip()) * Decimal('100000000'))
    except:
        return 0

def parse_lt_from_rs(rs_hex):
    try:
        b = bytes.fromhex(rs_hex)
        length = b[0]
        if 0 < length <= 4:
            lt_bytes = b[1:1 + length]
            return int.from_bytes(lt_bytes, 'little')
    except:
        return None
    return None

def bech32_verify_checksum(hrp, data):
    return bech32_polymod(bech32_hrp_expand(hrp) + data) == 1

def strict_bech32_decode(bech):
    CHARSET = 'qpzry9x8gf2tvdw0s3jn54khce6mua7l'
    if bech.lower() != bech and bech.upper() != bech:
        return (None, None)
    bech = bech.lower()
    pos = bech.rfind('1')
    if pos < 1 or pos + 7 > len(bech) or len(bech) > 90:
        return (None, None)
    hrp = bech[:pos]
    data = [CHARSET.find(x) for x in bech[pos + 1:]]

    def polymod(values):
        gen = [996825010, 642813549, 513874426, 1027748829, 705979059]
        chk = 1
        for v in values:
            b = chk >> 25
            chk = (chk & 33554431) << 5 ^ v
            for i in range(5):
                chk ^= gen[i] if b >> i & 1 else 0
        return chk
    hrp_exp = [ord(x) >> 5 for x in hrp] + [0] + [ord(x) & 31 for x in hrp]
    if polymod(hrp_exp + data) != 1:
        return (None, None)
    return (hrp, data[:-6])

def strict_parse_wif(wif):
    try:
        raw = base58.b58decode_check(wif)
        if raw[0] != 128:
            raise ValueError('Not a Mainnet WIF key! / 非主网私钥！')
        if len(raw) == 34 and raw[33] == 1:
            priv = raw[1:33]
            compressed = True
        elif len(raw) == 33:
            priv = raw[1:33]
            compressed = False
        else:
            raise ValueError('Malformed WIF length! / 私钥长度异常！')
        sk = SigningKey.from_string(priv, curve=SECP256k1)
        vk = sk.verifying_key.to_string()
        if compressed:
            pub = (b'\x02' if vk[63] % 2 == 0 else b'\x03') + vk[:32]
        else:
            pub = b'\x04' + vk
        return (priv, pub)
    except Exception as e:
        raise ValueError(f'WIF Invalid: {str(e)}')

def verify_and_parse_cltv(rs_hex, derived_pub):
    try:
        rs = bytes.fromhex(rs_hex)
        lt_len = rs[0]
        if not 1 <= lt_len <= 4:
            raise ValueError('Invalid Locktime length / 锁定时间长度异常')
        lt_val = int.from_bytes(rs[1:1 + lt_len], 'little')
        if rs[1 + lt_len] != 177 or rs[1 + lt_len + 1] != 117:
            raise ValueError('Missing OP_CLTV or OP_DROP / 缺失时间锁核心指令')
        pub_ptr = 1 + lt_len + 2
        pub_len = rs[pub_ptr]
        pub_in_script = rs[pub_ptr + 1:pub_ptr + 1 + pub_len]
        checksig_pos = pub_ptr + 1 + pub_len
        if checksig_pos >= len(rs) or rs[checksig_pos] != 172:
            raise ValueError('Missing OP_CHECKSIG / 缺失签名校验指令')
        if checksig_pos + 1 != len(rs):
            raise ValueError('CRITICAL: Script has trailing junk! / 严重警告：脚本尾部包含非法注入代码！这会导致资金被盗！')
        if pub_in_script != derived_pub:
            raise ValueError('Private Key does not match Public Key in Script! / 私钥与脚本公钥不匹配！')
        return lt_val
    except Exception as e:
        raise ValueError(f'Script Security Error: {str(e)}')
CHARSET = 'qpzry9x8gf2tvdw0s3jn54khce6mua7l'

def convertbits(data, frombits, tobits, pad=True):
    acc, bits, ret = (0, 0, [])
    for v in data:
        acc = acc << frombits | v
        bits += frombits
        while bits >= tobits:
            bits -= tobits
            ret.append(acc >> bits & (1 << tobits) - 1)
    if pad and bits:
        ret.append(acc << tobits - bits & (1 << tobits) - 1)
    return ret

def bech32_encode(hrp, data):

    def polymod(values):
        generator = [996825010, 642813549, 513874426, 1027748829, 705979059]
        chk = 1
        for v in values:
            top = chk >> 25
            chk = (chk & 33554431) << 5 ^ v
            for i in range(5):
                chk ^= generator[i] if top >> i & 1 else 0
        return chk
    combined = data + [0] * 6
    p = polymod([ord(x) >> 5 for x in hrp] + [0] + [ord(x) & 31 for x in hrp] + combined) ^ 1
    checksum = [p >> 5 * (5 - i) & 31 for i in range(6)]
    return hrp + '1' + ''.join([CHARSET[d] for d in data + checksum])

def addr_to_script(addr):
    addr = addr.strip()
    try:
        if addr.lower().startswith('bc1'):
            hrp, data = strict_bech32_decode(addr)
            if hrp is None or hrp != 'bc':
                raise ValueError('Invalid Bech32 Address or Checksum / Bech32 地址或校验和无效！')
            witver, witprog = (data[0], bytes(convertbits(data[1:], 5, 8, False)))
            return bytes([witver + 80 if witver > 0 else 0, len(witprog)]) + witprog
        else:
            decoded = base58.b58decode_check(addr)
            if decoded[0] == 0:
                return b'v\xa9\x14' + decoded[1:] + b'\x88\xac'
            if decoded[0] == 5:
                return b'\xa9\x14' + decoded[1:] + b'\x87'
            raise ValueError('Unknown Address Version / 未知地址版本')
    except Exception as e:
        raise ValueError(f'Address Error / 地址错误: {addr} ({str(e)})')

def sign_tx(inputs, outputs, nLockTime_val):
    nVersion = little(2, 4)
    nLockTime = little(nLockTime_val, 4)
    outputs_hex = b''.join([little(v, 8) + varint(len(s)) + s for v, s in outputs])
    hashPrevouts = hash256(b''.join([bytes.fromhex(i['txid'])[::-1] + little(i['vout'], 4) for i in inputs]))

    def get_seq(t):
        return 4294967294 if t in ('segwit', 'cltv') else 4294967295
    hashSequence = hash256(b''.join([little(get_seq(i['type']), 4) for i in inputs]))
    hashOutputs = hash256(outputs_hex)
    signed_inputs = []
    for idx, inp in enumerate(inputs):
        wif_str = inp['wif'].decode('utf-8')
        wif_raw = bytearray(base58.b58decode_check(wif_str))
        priv = wif_raw[1:33]
        is_comp = len(wif_raw) == 34
        sk = SigningKey.from_string(priv, curve=SECP256k1)
        vk_str = sk.verifying_key.to_string()
        pub = (b'\x02' if vk_str[63] % 2 == 0 else b'\x03') + vk_str[:32] if is_comp else b'\x04' + vk_str
        pkh = ripemd160(sha256(pub))
        if inp['type'] in ('segwit', 'cltv'):
            if inp['type'] == 'cltv':
                rs_bytes = bytes.fromhex(inp['rs'])
                script_code = varint(len(rs_bytes)) + rs_bytes
            else:
                script_code = b'\x19v\xa9\x14' + pkh + b'\x88\xac'
            preimage = nVersion + hashPrevouts + hashSequence + bytes.fromhex(inp['txid'])[::-1] + little(inp['vout'], 4) + script_code + little(inp['amt_sat'], 8) + little(get_seq(inp['type']), 4) + hashOutputs + nLockTime + little(1, 4)
            sig = sk.sign_digest_deterministic(hash256(preimage), hashfunc=hashlib.sha256, sigencode=util.sigencode_der_canonize) + b'\x01'
            signed_inputs.append({'wit': [sig, rs_bytes] if inp['type'] == 'cltv' else [sig, pub], 'scriptSig': b''})
        else:
            pre = nVersion + varint(len(inputs))
            for j, ij in enumerate(inputs):
                prev = bytes.fromhex(ij['txid'])[::-1] + little(ij['vout'], 4)
                this_input_seq_val = 4294967294 if ij['type'] in ('segwit', 'cltv') else 4294967295
                this_input_seq = little(this_input_seq_val, 4)
                if idx == j:
                    pre += prev + varint(25) + b'v\xa9\x14' + pkh + b'\x88\xac' + this_input_seq
                else:
                    pre += prev + b'\x00' + this_input_seq
            pre += varint(len(outputs)) + outputs_hex + nLockTime + little(1, 4)
            sig = sk.sign_digest_deterministic(hash256(pre), hashfunc=hashlib.sha256, sigencode=util.sigencode_der_canonize) + b'\x01'
            signed_inputs.append({'wit': [], 'scriptSig': varint(len(sig)) + sig + varint(len(pub)) + pub})
        secure_erase(wif_raw)
        secure_erase(priv)
    tx = nVersion + (b'\x00\x01' if any((i['wit'] for i in signed_inputs)) else b'') + varint(len(inputs))
    for i, inp in enumerate(inputs):
        tx += bytes.fromhex(inp['txid'])[::-1] + little(inp['vout'], 4) + varint(len(signed_inputs[i]['scriptSig'])) + signed_inputs[i]['scriptSig'] + little(get_seq(inp['type']), 4)
    tx += varint(len(outputs)) + outputs_hex
    has_witness = any(i['wit'] for i in signed_inputs)
    if has_witness:
        for i in signed_inputs:
            tx += varint(len(i['wit']))
            for item in i['wit']:
                tx += varint(len(item)) + item

    return (tx + nLockTime).hex()

class DateTimePicker(tk.Frame):

    def __init__(self, master, label_text, callback, **kwargs):
        super().__init__(master, **kwargs)
        self.callback = callback
        self.mode = tk.StringVar(value='time')
        top = tk.Frame(self)
        top.pack(fill='x')
        tk.Label(top, text=label_text, font=('Arial', 9, 'bold')).pack(side='left', padx=5)
        tk.Radiobutton(top, text='Time / 日期时间', variable=self.mode, value='time', command=self.sync).pack(side='left')
        tk.Radiobutton(top, text='Height / 区块高度', variable=self.mode, value='height', command=self.sync).pack(side='left')
        tk.Button(top, text='Reset to 0 (立即生效)', command=self.reset_to_zero, font=('Arial', 8), bg='#ffebee').pack(side='right')
        self.f_time = tk.Frame(self)
        self.f_time.pack(fill='x')
        now = datetime.now()
        self.cbs = []
        for i, (vals, defv) in enumerate([([str(x) for x in range(2024, 2101)], now.year), ([f'{x:02d}' for x in range(1, 13)], now.month), ([f'{x:02d}' for x in range(1, 32)], now.day), ([f'{x:02d}' for x in range(0, 24)], now.hour), ([f'{x:02d}' for x in range(0, 60)], now.minute)]):
            cb = ttk.Combobox(self.f_time, values=vals, width=5 if i == 0 else 3)
            cb.set(f'{defv:02d}' if defv < 100 else str(defv))
            cb.pack(side='left', padx=2)
            cb.bind('<<ComboboxSelected>>', self.sync)
            self.cbs.append(cb)
        self.cb_y = self.cbs[0]
        self.cb_m = self.cbs[1]
        self.cb_d = self.cbs[2]
        self.cb_h = self.cbs[3]
        self.cb_i = self.cbs[4]
        self.f_height = tk.Frame(self)
        self.h_ent = tk.Entry(self.f_height, width=15)
        self.h_ent.insert(0, '0')
        self.h_ent.pack(side='left', padx=5)
        self.h_ent.bind('<KeyRelease>', self.sync)
        self.lbl = tk.Label(self, text='', font=('Consolas', 8), fg='#666', anchor='w')
        self.lbl.pack(fill='x', padx=5)
        self.sync()

    def reset_to_zero(self):
        self.mode.set('height')
        self.h_ent.delete(0, tk.END)
        self.h_ent.insert(0, '0')
        self.sync()

    def sync(self, e=None):
        try:
            if self.mode.get() == 'time':
                self.f_height.pack_forget()
                self.f_time.pack(fill='x')
                dt = datetime.strptime(f'{self.cbs[0].get()}-{self.cbs[1].get()}-{self.cbs[2].get()} {self.cbs[3].get()}:{self.cbs[4].get()}:00', '%Y-%m-%d %H:%M:%S')
                val = int(dt.timestamp())
                self.lbl.config(text=f"TS: {val} | UTC: {dt.astimezone(timezone.utc).strftime('%Y-%m-%d %H:%M:%S')}")
                self.callback(val)
            else:
                self.f_time.pack_forget()
                self.f_height.pack(fill='x')
                val = int(self.h_ent.get())
                self.lbl.config(text=f'Block Height: {val}')
                self.callback(val)
        except:
            self.lbl.config(text='Invalid Input / 输入错误')

class OfflineSignerApp:

    def __init__(self, root):
        self.root = root
        self.root.title('BTC Offline Signer PRO  by @BTCDAGE - 比特币离线签名旗舰版 by 达哥(@BTCDAGE)')
        self.root.geometry('980x750')
        self.inputs_ui = []
        self.gen_val = 0
        self.sign_val = 0
        self.nb = ttk.Notebook(self.root)
        self.nb.pack(fill='both', expand=True, padx=10, pady=10)
        self.tab1 = tk.Frame(self.nb)
        self.nb.add(self.tab1, text=' 1. Address Generator / 地址生成 ')
        self.setup_gen_tab()
        self.tab2 = tk.Frame(self.nb)
        self.nb.add(self.tab2, text=' 2. Offline Signer / 离线签名 ')
        self.setup_sign_tab()

    def setup_gen_tab(self):
        f = tk.Frame(self.tab1, padx=25, pady=20)
        f.pack(fill='both')
        tk.Label(f, text='Public Key (Hex / 33 or 65 bytes) / 公钥(十六进制):', font=('Arial', 9, 'bold')).pack(anchor='w')
        self.g_pub = tk.Entry(f, width=85, font=('Consolas', 10))
        self.g_pub.pack(pady=5)
        self.g_dt = DateTimePicker(f, 'Lock Until / 锁定至 (时间或高度):', lambda v: setattr(self, 'gen_val', v))
        self.g_dt.pack(fill='x', pady=15)
        tk.Button(f, text='Generate P2WSH CLTV Address / 生成时间锁地址', bg='#1565c0', fg='white', font=('Arial', 10, 'bold'), command=self.do_generate, height=2).pack(fill='x', pady=10)
        self.g_res = tk.Text(f, height=16, font=('Consolas', 10), bg='#f8f9fa', padx=10, pady=10)
        self.g_res.pack(fill='x')
        tk.Label(f, text='⚠️ 重要提示 / WARNING：\n请务必离线保存 Redeem Script！丢失它将导致资金永久无法解锁。\nRedeem Script is REQUIRED for spending. Losing it results in permanent loss of funds.', fg='red', justify='left').pack(anchor='w', pady=10)

    def setup_sign_tab(self):
        warn_f = tk.Frame(self.tab2, bg='#fff3cd', bd=1, relief='solid')
        warn_f.pack(fill='x', padx=15, pady=(10, 0))
        warn_text = '⚠️ 安全须知 (Security Notice)：\n1. 本工具仅适用于完全离线的可信环境！(Offline & Air-gapped use ONLY!)\n2. 您必须确保填入的 UTXO 金额与链上 100% 准确，否则可能损失资金！(UTXO amounts must be 100% accurate!)\n3. 输入(花费)仅支持单签 P2PKH(1...)、P2WPKH(bc1q...) 与 CLTV时间锁；不支持花费 Taproot；允许向 Taproot 转账。'
        tk.Label(warn_f, text=warn_text, fg='#856404', bg='#fff3cd', font=('Arial', 9, 'bold'), justify='left').pack(padx=10, pady=5, anchor='w')
        header = tk.Frame(self.tab2, padx=15, pady=5)
        header.pack(fill='x')
        tk.Label(header, text='1. UTXO Inputs / 投入资产录入:', font=('Arial', 10, 'bold')).pack(side='left')
        tk.Button(header, text='+ Add UTXO / 添加输入', command=self.add_input_row, bg='#e8f5e9').pack(side='right')
        self.canvas = tk.Canvas(self.tab2, height=260, bg='#fafafa', relief='ridge', bd=1)
        self.scroll_f = tk.Frame(self.canvas, bg='#fafafa')
        sb = ttk.Scrollbar(self.tab2, orient='vertical', command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=sb.set)
        sb.pack(side='right', fill='y')
        self.canvas.pack(fill='x', padx=15)
        self.canvas.create_window((0, 0), window=self.scroll_f, anchor='nw')
        self.scroll_f.bind('<Configure>', lambda e: self.canvas.configure(scrollregion=self.canvas.bbox('all')))
        mid = tk.LabelFrame(self.tab2, text=' 2. Transaction Settings / 交易与费率设置 ', padx=15, pady=10)
        mid.pack(fill='x', padx=15, pady=10)
        tk.Label(mid, text='Recipient / 接收地址:').grid(row=0, column=0, sticky='e')
        self.to_addr = tk.Entry(mid, width=45)
        self.to_addr.grid(row=0, column=1, padx=5, pady=2)
        tk.Label(mid, text='Amount / 金额(BTC):').grid(row=0, column=2, sticky='e')
        self.amt = tk.Entry(mid, width=12)
        self.amt.grid(row=0, column=3, padx=5)
        tk.Label(mid, text='Change / 找零地址:').grid(row=1, column=0, sticky='e')
        self.chg_addr = tk.Entry(mid, width=45)
        self.chg_addr.grid(row=1, column=1, padx=5, pady=2)
        tk.Label(mid, text='Fee / 矿工费设置:').grid(row=2, column=0, sticky='e')
        self.fee_mode = tk.IntVar(value=1)
        tk.Radiobutton(mid, text='Rate(sat/vB)', variable=self.fee_mode, value=1).grid(row=2, column=1, sticky='w')
        self.f_rate = tk.Entry(mid, width=10)
        self.f_rate.insert(0, '1.5')
        self.f_rate.grid(row=2, column=1, padx=(100, 0), sticky='w')
        tk.Radiobutton(mid, text='Fixed(BTC)', variable=self.fee_mode, value=2).grid(row=2, column=2, sticky='w')
        self.f_fixed = tk.Entry(mid, width=12)
        self.f_fixed.grid(row=2, column=3, sticky='w')
        self.s_dt = DateTimePicker(mid, 'TX Locktime / 交易锁定期 (必须 >= 脚本设定):', lambda v: setattr(self, 'sign_val', v))
        self.s_dt.grid(row=3, column=0, columnspan=4, pady=10, sticky='w')
        tk.Button(self.tab2, text='🔐 Sign & Show Receipt / 签署交易并生成详情小票', bg='#2e7d32', fg='white', font=('Arial', 11, 'bold'), height=2, command=self.do_sign).pack(fill='x', padx=15, pady=5)
        self.add_input_row()

    def add_input_row(self):
        row = tk.Frame(self.scroll_f, pady=8, padx=8, bd=1, relief='groove', bg='#f5f5f5')
        row.pack(fill='x', pady=2)
        f1 = tk.Frame(row, bg='#f5f5f5')
        f1.pack(fill='x')
        tk.Label(f1, text='TXID:').pack(side='left')
        tid = tk.Entry(f1, width=35)
        tid.pack(side='left', padx=2)
        tk.Label(f1, text='VOUT:').pack(side='left')
        vout = tk.Entry(f1, width=3)
        vout.insert(0, '0')
        vout.pack(side='left', padx=2)
        tk.Label(f1, text='BTC:').pack(side='left')
        amt = tk.Entry(f1, width=10)
        amt.pack(side='left', padx=2)
        f2 = tk.Frame(row, bg='#f5f5f5')
        f2.pack(fill='x', pady=2)
        tk.Label(f2, text='WIF Key:').pack(side='left')
        wif = tk.Entry(f2, width=38, show='*')
        wif.pack(side='left', padx=2)
        t_var = tk.StringVar(value='segwit')
        tk.Radiobutton(f2, text='P2WPKH', variable=t_var, value='segwit', bg='#f5f5f5').pack(side='left')
        tk.Radiobutton(f2, text='Legacy', variable=t_var, value='legacy', bg='#f5f5f5').pack(side='left')
        tk.Radiobutton(f2, text='CLTV(P2WSH)', variable=t_var, value='cltv', fg='red', bg='#f5f5f5', font=('Arial', 9, 'bold')).pack(side='left')
        rs_frame = tk.Frame(row, bg='#f5f5f5')
        tk.Label(rs_frame, text='Redeem Script(Hex) *CLTV 必填*:', fg='blue', font=('Arial', 9)).pack(side='left')
        rs_ent = tk.Entry(rs_frame, width=65)
        rs_ent.pack(side='left', padx=5)

        def toggle(*a):
            rs_frame.pack(fill='x') if t_var.get() == 'cltv' else rs_frame.pack_forget()
        t_var.trace('w', toggle)
        self.inputs_ui.append({'tid': tid, 'vout': vout, 'amt': amt, 'wif': wif, 'type': t_var, 'rs': rs_ent})

    def do_generate(self):
        try:
            pub_hex = self.g_pub.get().strip()
            pub_b = bytes.fromhex(pub_hex)
            if len(pub_b) not in (33, 65):
                raise ValueError('Pubkey must be 33 or 65 bytes.')
            script = script_push_data(encode_script_num(self.gen_val)) + b'\xb1u' + script_push_data(pub_b) + b'\xac'
            addr = bech32_encode('bc', [0] + convertbits(sha256(script), 8, 5))
            if self.g_dt.mode.get() == 'time':
                y = self.g_dt.cb_y.get()
                m = self.g_dt.cb_m.get()
                d = self.g_dt.cb_d.get()
                h = self.g_dt.cb_h.get()
                i = self.g_dt.cb_i.get()
                selected_time = f'{y}-{m}-{d} {h}:{i}'
            else:
                selected_time = f'Block Height / 区块高度: {self.gen_val}'
            output_content = f'--- GENERATED SUCCESS / 生成成功 ---\n\nPublic Key / 公钥:\n{pub_hex}\n\nSelected Time / 选择时间:\n{selected_time}\n\nAddress / 锁定地址:\n{addr}\n\nRedeem Script / 赎回脚本:\n{script.hex()}\n\nLock Value / 锁定值: {self.gen_val}\n'
            self.g_res.config(state='normal')
            self.g_res.delete('1.0', tk.END)
            self.g_res.insert(tk.END, output_content)
            self.g_res.config(state='disabled')
            filename = f'{addr}.txt'
            with open(filename, 'w', encoding='utf-8') as f:
                f.write(output_content)
            abs_path = os.path.abspath(filename)
            messagebox.showinfo('Saved / 详情已保存', f'Generation Success!\nDetails saved to current directory:\n\n{filename}\n\n生成成功！详情已自动保存至同目录下的 TXT 文件：\n{filename}\n\n请务必备份此文件，防止丢币！')
        except Exception as e:
            messagebox.showerror('Error / 错误', f'Generation failed: {e}')

    def do_sign(self):
        allocated_wifs = []
        try:
            ins = []
            total_in = 0
            est_vsize = 10.5
            to_a = self.to_addr.get().strip()
            chg_a = self.chg_addr.get().strip()
            if not to_a:
                raise ValueError('Recipient address required! / 请填写接收地址！')
            if not chg_a:
                raise ValueError('Change address required! / 请填写找零地址！')
            if to_a == chg_a:
                raise ValueError('Recipient cannot be Change address! / 接收与找零地址不能相同！')
            send_sat = btc_to_sat(self.amt.get())
            if send_sat < 546:
                raise ValueError('Sending amount is below dust limit! / 转出金额低于 546 sat 粉尘限制！')
            inputs_summary = ''
            for i, ui in enumerate(self.inputs_ui):
                tid = ui['tid'].get().strip()
                if not tid:
                    continue
                if not re.fullmatch('[0-9a-fA-F]{64}', tid):
                    raise ValueError(f'Input #{i + 1} TXID Error: Must be 64 hex characters!')
                vout_str = ui['vout'].get().strip()
                if not vout_str.isdigit() or int(vout_str) < 0:
                    raise ValueError(f'Input #{i + 1} VOUT Error: Must be non-negative integer!')
                v_sat = btc_to_sat(ui['amt'].get())
                if v_sat <= 0:
                    raise ValueError(f'Input #{i + 1} amount must > 0!')
                total_in += v_sat
                wif_str = ui['wif'].get().strip()
                wif_bytes = bytearray(wif_str.encode('utf-8'))
                allocated_wifs.append(wif_bytes)
                priv, d_pub = self.strict_parse_wif_internally(wif_bytes)
                pkh = ripemd160(sha256(d_pub))
                i_type = ui['type'].get()
                rs_hex = ui['rs'].get().strip()
                if i_type == 'segwit':
                    est_vsize += 68
                    derived_addr = bech32_encode('bc', [0] + convertbits(pkh, 8, 5))
                elif i_type == 'legacy':
                    est_vsize += 148
                    derived_addr = base58.b58encode_check(b'\x00' + pkh).decode()
                elif i_type == 'cltv':
                    est_vsize += 112
                    s_lt = verify_and_parse_cltv(rs_hex, d_pub)
                    if self.sign_val < s_lt:
                        raise ValueError(f'Input #{i + 1} Locktime Error: TX ({self.sign_val}) < Script ({s_lt})')
                    script_hash = sha256(bytes.fromhex(rs_hex))
                    derived_addr = bech32_encode('bc', [0] + convertbits(script_hash, 8, 5))
                inputs_summary += f'  #{i + 1}: {derived_addr} ({v_sat / 100000000.0} BTC)\n'
                ins.append({'txid': tid, 'vout': int(vout_str), 'amt_sat': v_sat, 'wif': wif_bytes, 'type': i_type, 'rs': rs_hex})
            if not ins:
                raise ValueError('No UTXO data! / 未录入数据')
            if self.fee_mode.get() == 1:
                rate = float(self.f_rate.get())
                fee = int(rate * est_vsize)
            else:
                fee = btc_to_sat(self.f_fixed.get())
                rate = fee / est_vsize
            if fee > 500000:
                raise ValueError(f'Fee {fee / 100000000.0:.8f} BTC exceeds hard limit! / 手续费超过 0.005 BTC 硬限制！')
            elif fee > 20000:
                if not messagebox.askyesno('High Fee Warning', f'⚠️ Miner Fee is unusually high: {fee / 100000000.0:.8f} BTC!\n矿工费异常偏高，确定继续吗？'):
                    return
            diff = total_in - send_sat - fee
            dust_notice = ''
            if diff < 0:
                raise ValueError(f'Insufficient Funds! Shortage: {abs(diff) / 100000000.0:.8f} BTC / 余额不足！')
            elif 0 < diff < 546:
                fee += diff
                diff = 0
                dust_notice = '\n⚠️ Dust change < 546 sats merged into fee / 极小找零已并入矿工费'
            confirm_msg = f'--- UTXO Ownership / 拟花费资产归属 ---\n{inputs_summary}\n--- Transaction Review / 交易核对 ---\n🚀 Send / 转出: {send_sat / 100000000.0:.8f} BTC\n🎯 To / 接收: {to_a}\n⛏️ Fee / 矿工费: {fee / 100000000.0:.8f} BTC (~{rate:.1f} sat/vB)\n💰 Change / 找零: {diff / 100000000.0:.8f} BTC\n🏠 Change Addr / 找零地址: {chg_a}\n{dust_notice}\n\nPROCEED TO SIGN? / 确认一切无误并签名？'
            if not messagebox.askyesno('Final Confirmation / 最终确认', confirm_msg):
                return
            outs = [(send_sat, addr_to_script(to_a))]
            if diff >= 546:
                outs.append((diff, addr_to_script(chg_a)))
            raw_hex = sign_tx(ins, outs, self.sign_val)
            for ui in self.inputs_ui:
                ui['wif'].delete(0, tk.END)
            self.show_receipt_popup(raw_hex, send_sat, fee, diff, to_a, int(est_vsize))
        except Exception as e:
            messagebox.showerror('Security Guard / 安全拦截', str(e))
        finally:
            for w in allocated_wifs:
                secure_erase(w)

    def strict_parse_wif_internally(self, wif_bytes):
        raw = base58.b58decode_check(wif_bytes.decode('utf-8'))
        if raw[0] != 128:
            raise ValueError('Not a Mainnet Key! / 仅支持比特币主网私钥！')
        priv = raw[1:33]
        sk = SigningKey.from_string(priv, curve=SECP256k1)
        vk = sk.verifying_key.to_string()
        pub = (b'\x02' if vk[63] % 2 == 0 else b'\x03') + vk[:32] if len(raw) == 34 else b'\x04' + vk
        return (priv, pub)

    def show_receipt_popup(self, raw, send, fee, change, to_addr, est_vsize):
        global qr_win_ref
        if qr_win_ref and qr_win_ref.winfo_exists():
            qr_win_ref.destroy()
        qr_win_ref = tk.Toplevel(self.root)
        qr_win_ref.title('Transaction Receipt / 交易签名详情小票')
        qr_win_ref.geometry('620x880')
        qr_win_ref.configure(bg='white')
        tk.Label(qr_win_ref, text='✅ SIGNED SUCCESSFULLY / 签名成功', fg='#2e7d32', bg='white', font=('Arial', 12, 'bold')).pack(pady=10)
        qr = qrcode.QRCode(box_size=4, border=2)
        qr.add_data(raw)
        qr.make(fit=True)
        qr_img = ImageTk.PhotoImage(qr.make_image(fill_color='black', back_color='white'))
        qr_lbl = tk.Label(qr_win_ref, image=qr_img, bg='white')
        qr_lbl.image = qr_img
        qr_lbl.pack()
        receipt_f = tk.Frame(qr_win_ref, bg='#f9f9f9', padx=20, pady=20, relief='solid', bd=1)
        receipt_f.pack(fill='both', padx=30, pady=10, expand=True)
        details = f'🚀 Send / 转出金额: {send / 100000000.0:.8f} BTC\n🎯 To / 接收地址: {to_addr}\n------------------------------------------\n⛏️ Miner Fee / 矿工费: {fee / 100000000.0:.8f} BTC\n💰 Change / 找零金额: {change / 100000000.0:.8f} BTC\n📦 VSize / 估算体积: ~{est_vsize} vB\n🔒 Locktime / 锁定期: {self.sign_val}\n------------------------------------------\nRaw Hex (Full) / 原始十六进制数据:'
        tk.Label(receipt_f, text=details, justify='left', bg='#f9f9f9', font=('Consolas', 10)).pack(anchor='w')
        hex_text = tk.Text(receipt_f, height=8, font=('Consolas', 9), bg='white')
        hex_text.insert('1.0', raw)
        hex_text.pack(fill='x', pady=5)
        tk.Button(qr_win_ref, text='📋 Copy Raw Hex / 复制十六进制数据', command=lambda: [self.root.clipboard_clear(), self.root.clipboard_append(raw), messagebox.showinfo('Copied', 'Hex copied!')]).pack(pady=10)
if __name__ == '__main__':
    root = tk.Tk()
    app = OfflineSignerApp(root)
    root.mainloop()
