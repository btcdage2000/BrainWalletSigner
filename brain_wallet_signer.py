# -*- coding: utf-8 -*-
"""
-------------------------------------------------
Project:   Brain Wallet Signer
Author:    @BTCDage
Nostr:     npub17ahz4xa3hvkvvhh4wguzzqknp8p7l5nyzzqc3z53uq538r5qgn0q40z7pw
License:   MIT License
Source:    https://github.com/btcdage2000/BrainWalletSigner
-------------------------------------------------
"""

import hashlib, base58, qrcode, re
import tkinter as tk
from tkinter import ttk, messagebox
from PIL import ImageTk
from ecdsa import SigningKey, SECP256k1, util
from decimal import Decimal, InvalidOperation
qr_win = None

def sha256(x):
    return hashlib.sha256(x).digest()

def hash256(x):
    return sha256(sha256(x))

def ripemd160(x):
    return hashlib.new('ripemd160', x).digest()

def little(n, l):
    return n.to_bytes(l, 'little')

def varint(i):
    if i < 253:
        return bytes([i])
    elif i <= 65535:
        return b'\xfd' + little(i, 2)
    elif i <= 4294967295:
        return b'\xfe' + little(i, 4)
    else:
        return b'\xff' + little(i, 8)

def btc_to_sat(b_str):
    try:
        val = str(b_str).strip()
        if not val:
            return 0
        return int(Decimal(val) * Decimal('100000000'))
    except:
        return 0

def txid_le(txid_hex):
    return bytes.fromhex(txid_hex)[::-1]
CHARSET = 'qpzry9x8gf2tvdw0s3jn54khce6mua7l'

def bech32_polymod(values):
    generator = [996825010, 642813549, 513874426, 1027748829, 705979059]
    chk = 1
    for value in values:
        top = chk >> 25
        chk = (chk & 33554431) << 5 ^ value
        for i in range(5):
            chk ^= generator[i] if top >> i & 1 else 0
    return chk

def bech32_hrp_expand(hrp):
    return [ord(x) >> 5 for x in hrp] + [0] + [ord(x) & 31 for x in hrp]

def bech32_verify_checksum(hrp, data):
    poly = bech32_polymod(bech32_hrp_expand(hrp) + data)
    return poly in (1, 734539939)

def bech32_decode(bech):
    if any((ord(x) < 33 or ord(x) > 126 for x in bech)) or (bech.lower() != bech and bech.upper() != bech):
        return (None, None)
    bech = bech.lower()
    pos = bech.rfind('1')
    if pos < 1 or pos + 7 > len(bech) or len(bech) > 90:
        return (None, None)
    if not all((x in CHARSET for x in bech[pos + 1:])):
        return (None, None)
    hrp = bech[:pos]
    data = [CHARSET.find(x) for x in bech[pos + 1:]]
    if not bech32_verify_checksum(hrp, data):
        return (None, None)
    return (hrp, data[:-6])

def convertbits(data, frombits, tobits, pad=True):
    acc = 0
    bits = 0
    ret = []
    maxv = (1 << tobits) - 1
    for v in data:
        acc = acc << frombits | v
        bits += frombits
        while bits >= tobits:
            bits -= tobits
            ret.append(acc >> bits & maxv)
    if pad and bits:
        ret.append(acc << tobits - bits & maxv)
    return ret

def addr_to_script(addr):
    addr = addr.strip()
    try:
        if addr.lower().startswith('bc1'):
            hrp, data = bech32_decode(addr)
            if hrp is None:
                raise ValueError('Invalid Bech32 Checksum / Bech32 校验和错误 (地址可能输入有误)')
            witver = data[0]
            witprog = bytes(convertbits(data[1:], 5, 8, False))
            op = witver + 80 if witver > 0 else 0
            return bytes([op, len(witprog)]) + witprog
        else:
            decoded = base58.b58decode_check(addr)
            ver, payload = (decoded[0], decoded[1:])
            if ver == 0:
                return b'v\xa9\x0c' + payload + b'\x88\xac'
            elif ver == 5:
                return b'\xa9\x0c' + payload + b'\x87'
            else:
                raise ValueError()
    except Exception as e:
        msg = str(e) if str(e) else f'Address Format Error / 地址格式错误: {addr}'
        raise ValueError(msg)

def get_key_pair(wif):
    d = base58.b58decode_check(wif)
    priv_bytes = d[1:33]
    is_compressed = len(d) == 34 and d[33] == 1
    sk = SigningKey.from_string(priv_bytes, curve=SECP256k1)
    vk = sk.verifying_key.to_string()
    if is_compressed:
        prefix = b'\x02' if vk[63] % 2 == 0 else b'\x03'
        pub_bytes = prefix + vk[:32]
    else:
        pub_bytes = b'\x04' + vk
    pkh = ripemd160(sha256(pub_bytes))
    return (priv_bytes, pub_bytes, pkh)

def estimate_vsize(in_seg, in_leg, out_count):
    vsize = 10.5 + in_seg * 68 + in_leg * 148 + out_count * 34
    return int(vsize) + 1

def sign_multisig_tx(inputs_list, outputs):
    nVersion = little(2, 4)
    nLockTime = little(0, 4)
    outputs_hex = b''.join([little(val, 8) + varint(len(scr)) + scr for val, scr in outputs])
    hashPrevouts = hash256(b''.join([txid_le(i['txid']) + little(i['vout'], 4) for i in inputs_list]))
    hashSequence = hash256(b''.join([little(4294967294, 4) for _ in inputs_list]))
    hashOutputs = hash256(outputs_hex)
    signed_inputs = []
    for idx, inp in enumerate(inputs_list):
        priv_bytes, pub_bytes, pkh = get_key_pair(inp['wif'])
        sk = SigningKey.from_string(priv_bytes, curve=SECP256k1)
        if inp['type'] == 'segwit':
            script_code = b'\x19v\xa9\x14' + pkh + b'\x88\xac'
            preimage = nVersion + hashPrevouts + hashSequence + txid_le(inp['txid']) + little(inp['vout'], 4) + script_code + little(inp['amt_sat'], 8) + little(4294967294, 4) + hashOutputs + nLockTime + little(1, 4)
            msg_hash = hash256(preimage)
            sig = sk.sign_digest_deterministic(msg_hash, hashfunc=hashlib.sha256, sigencode=util.sigencode_der_canonize) + b'\x01'
            signed_inputs.append({'witness': [sig, pub_bytes], 'scriptSig': b''})
        else:
            pre = nVersion + varint(len(inputs_list))
            for j, inp_j in enumerate(inputs_list):
                prevout = txid_le(inp_j['txid']) + little(inp_j['vout'], 4)
                if idx == j:
                    s_pubkey = b'v\xa9\x14' + pkh + b'\x88\xac'
                    pre += prevout + varint(len(s_pubkey)) + s_pubkey + little(4294967294, 4)
                else:
                    pre += prevout + b'\x00' + little(4294967294, 4)
            pre += varint(len(outputs)) + outputs_hex + nLockTime + little(1, 4)
            msg_hash = hash256(pre)
            sig = sk.sign_digest_deterministic(msg_hash, hashfunc=hashlib.sha256, sigencode=util.sigencode_der_canonize) + b'\x01'
            script_sig = varint(len(sig)) + sig + varint(len(pub_bytes)) + pub_bytes
            signed_inputs.append({'witness': [], 'scriptSig': script_sig})
    has_witness = any((i['witness'] for i in signed_inputs))
    res = nVersion
    if has_witness:
        res += b'\x00\x01'
    res += varint(len(inputs_list))
    for i, inp in enumerate(inputs_list):
        res += txid_le(inp['txid']) + little(inp['vout'], 4) + varint(len(signed_inputs[i]['scriptSig'])) + signed_inputs[i]['scriptSig'] + little(4294967294, 4)
    res += varint(len(outputs)) + outputs_hex
    if has_witness:
        for i in signed_inputs:
            res += varint(len(i['witness']))
            for item in i['witness']:
                res += varint(len(item)) + item
    res += nLockTime
    return res.hex()

class OfflineSignerApp:

    def __init__(self, root):
        self.root = root
        self.root.title('BTC Offline Signer by @BTCDAGE / 比特币离线签名工具 by 达哥(@BTCDAGE)')
        self.root.geometry('820x950')
        self.inputs_ui = []
        self.setup_main_ui()

    def setup_main_ui(self):
        container = tk.Frame(self.root, padx=15, pady=5)
        container.pack(fill='both', expand=True)
        warn_f = tk.Frame(container, bg='#fff3cd', bd=1, relief='solid')
        warn_f.pack(fill='x', pady=(0, 10))
        warn_text = '⚠️ 安全须知 (Security Notice)：\n1. 本工具仅适用于完全离线的可信环境！(Offline & Air-gapped use ONLY!)\n2. 您必须确保填入的 UTXO 金额与链上 100% 准确！(UTXO amounts must be 100% accurate!)\n3. 输入(花费)仅支持单签 P2PKH(1...) 与 P2WPKH(bc1q...)；不允许花费 Taproot；但允许向 Taproot(bc1p...) 转账。'
        tk.Label(warn_f, text=warn_text, fg='#856404', bg='#fff3cd', font=('Arial', 9, 'bold'), justify='left').pack(padx=10, pady=5, anchor='w')
        tk.Label(container, text='1. UTXO Management / UTXO 管理 (拟投入资产):', font=('Arial', 10, 'bold')).pack(anchor='w')
        self.canvas = tk.Canvas(container, height=220, bg='#fcfcfc', relief='ridge', bd=2)
        self.scroll_frame = tk.Frame(self.canvas, bg='#fcfcfc')
        self.scrollbar = ttk.Scrollbar(container, orient='vertical', command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=self.scrollbar.set)
        self.scrollbar.pack(side='right', fill='y')
        self.canvas.pack(fill='x', pady=2)
        self.canvas.create_window((0, 0), window=self.scroll_frame, anchor='nw')
        self.scroll_frame.bind('<Configure>', lambda e: self.canvas.configure(scrollregion=self.canvas.bbox('all')))
        tk.Button(container, text='+ Add Input / 添加 UTXO 输入', command=self.add_input_row, bg='#e8f5e9').pack(anchor='w', pady=2)
        ttk.Separator(container, orient='horizontal').pack(fill='x', pady=8)
        tk.Label(container, text='2. Recipient & Change / 接收与找零设置:', font=('Arial', 10, 'bold')).pack(anchor='w')
        f2 = tk.Frame(container)
        f2.pack(fill='x')
        tk.Label(f2, text='Recipient Address / 接收方地址:').grid(row=0, column=0, sticky='w')
        self.to_addr = tk.Entry(f2, width=65)
        self.to_addr.grid(row=0, column=1, padx=5, pady=2)
        tk.Label(f2, text='Amount / 转账金额 (BTC):').grid(row=1, column=0, sticky='w')
        self.send_amt = tk.Entry(f2, width=25)
        self.send_amt.grid(row=1, column=1, sticky='w', padx=5)
        tk.Label(f2, text='Change Address / 找零地址 (Required):', fg='blue').grid(row=2, column=0, sticky='w')
        self.change_addr = tk.Entry(f2, width=65)
        self.change_addr.grid(row=2, column=1, padx=5, pady=2)
        tk.Label(container, text='3. Miner Fee Settings / 矿工费设置:', fg='#ff4500', font=('Arial', 10, 'bold')).pack(anchor='w', pady=(5, 0))
        self.fee_mode = tk.IntVar(value=1)
        fee_f = tk.Frame(container)
        fee_f.pack(fill='x')
        tk.Radiobutton(fee_f, text='Rate / 费率 (sat/vB)', variable=self.fee_mode, value=1, command=self.update_fee_ui).grid(row=0, column=0)
        self.fee_rate = tk.Entry(fee_f, width=10)
        self.fee_rate.insert(0, '1.1')
        self.fee_rate.grid(row=0, column=1, padx=5)
        tk.Radiobutton(fee_f, text='Fixed / 固定 (BTC)', variable=self.fee_mode, value=2, command=self.update_fee_ui).grid(row=0, column=2)
        self.fee_btc = tk.Entry(fee_f, width=15, state='disabled')
        self.fee_btc.grid(row=0, column=3, padx=5)
        tk.Button(container, text='🔐 Verify & Sign / 验证并签署交易', command=self.process_sign, bg='#1b5e20', fg='white', font=('Arial', 11, 'bold'), height=2).pack(fill='x', pady=10)
        out_f = tk.Frame(container)
        out_f.pack(fill='x')
        tk.Label(out_f, text='Raw Hex / 生成的原始十六进制交易:').pack(side='left')
        tk.Button(out_f, text='📋 Copy Hex / 复制内容', command=self.copy_hex, bg='#eeeeee').pack(side='right')
        self.raw_out = tk.Text(container, height=4, bg='#f5f5f5', font=('Consolas', 9))
        self.raw_out.pack(fill='x', pady=2)
        self.summary_lbl = tk.Label(container, text='Fill data and click Verify / 请填写数据并点击验证...', justify='left', font=('Consolas', 10), bg='#fff9c4', relief='solid', bd=1, padx=10, pady=8, wraplength=760)
        self.summary_lbl.pack(fill='x', pady=5)
        self.add_input_row()
        self.update_fee_ui()

    def update_fee_ui(self):
        if self.fee_mode.get() == 1:
            self.fee_rate.config(state='normal')
            self.fee_btc.config(state='disabled')
        else:
            self.fee_btc.config(state='normal')
            self.fee_rate.config(state='disabled')

    def copy_hex(self):
        content = self.raw_out.get('1.0', tk.END).strip()
        if content:
            self.root.clipboard_clear()
            self.root.clipboard_append(content)
            messagebox.showinfo('Success / 成功', 'Hex copied to clipboard / 已复制到剪贴板')

    def add_input_row(self):
        row = tk.Frame(self.scroll_frame, pady=5, padx=5, bd=1, relief='groove')
        row.pack(fill='x', pady=2)
        tk.Label(row, text=f'#{len(self.inputs_ui) + 1} TXID:').grid(row=0, column=0)
        txid = tk.Entry(row, width=35)
        txid.grid(row=0, column=1, padx=2)
        tk.Label(row, text='VOUT:').grid(row=0, column=2)
        vout = tk.Entry(row, width=3)
        vout.insert(0, '0')
        vout.grid(row=0, column=3, padx=2)
        tk.Label(row, text='Amt / 金额:').grid(row=0, column=4)
        amt = tk.Entry(row, width=10)
        amt.grid(row=0, column=5, padx=2)
        tk.Label(row, text='WIF Key / 私钥:').grid(row=1, column=0)
        wif = tk.Entry(row, width=45, show='*')
        wif.grid(row=1, column=1, columnspan=2, pady=2, sticky='w')
        t_var = tk.StringVar(value='segwit')
        tk.Radiobutton(row, text='bc1q...', variable=t_var, value='segwit').grid(row=1, column=3)
        tk.Radiobutton(row, text='1...', variable=t_var, value='legacy').grid(row=1, column=4)
        self.inputs_ui.append({'txid': txid, 'vout': vout, 'amt': amt, 'wif': wif, 'type': t_var})

    def process_sign(self):
        global qr_win
        try:
            to_address = self.to_addr.get().strip()
            chg_addr = self.change_addr.get().strip()
            if not to_address:
                raise ValueError('Recipient address required! / 请填写接收方地址！')
            if not chg_addr:
                raise ValueError('Change address required! / 请填写找零地址！')
            try:
                script_to = addr_to_script(to_address)
            except Exception as e:
                raise ValueError(f'Recipient Address Error / 接收方地址错误:\n{e}')
            try:
                script_chg = addr_to_script(chg_addr)
            except Exception as e:
                raise ValueError(f'Change Address Error / 找零地址错误:\n{e}')
            send_v = btc_to_sat(self.send_amt.get())
            if send_v < 546:
                raise ValueError('Sending amount is below dust limit (546 sats)!\n转出金额低于粉尘限制，交易将被全网拒绝！')
            in_data = []
            total_in = 0
            seg_c = 0
            leg_c = 0
            for i, ui in enumerate(self.inputs_ui):
                tid = ui['txid'].get().strip()
                if not tid:
                    continue
                if not re.fullmatch('[0-9a-fA-F]{64}', tid):
                    raise ValueError(f'Input #{i + 1} TXID Error: Must be 64 hex characters!\nUTXO #{i + 1} 的 TXID 格式错误，必须是完整的 64 位十六进制字符！')
                vout_str = ui['vout'].get().strip()
                if not vout_str.isdigit() or int(vout_str) < 0:
                    raise ValueError(f'Input #{i + 1} VOUT Error: Must be a non-negative integer!\nUTXO #{i + 1} 的 VOUT 错误，必须是大于等于 0 的数字！')
                vout_int = int(vout_str)
                v = btc_to_sat(ui['amt'].get())
                if v <= 0:
                    raise ValueError(f'Input #{i + 1} UTXO amount must be greater than 0!\nUTXO金额异常，必须大于0！')
                total_in += v
                if ui['type'].get() == 'segwit':
                    seg_c += 1
                else:
                    leg_c += 1
                in_data.append({'txid': tid, 'vout': int(ui['vout'].get()), 'amt_sat': v, 'wif': ui['wif'].get().strip(), 'type': ui['type'].get()})
            if not in_data:
                raise ValueError('No UTXO data! / 请填写 UTXO 数据')
            vsize = estimate_vsize(seg_c, leg_c, 2)
            if self.fee_mode.get() == 1:
                rate = float(self.fee_rate.get())
                fee = int(rate * vsize)
            else:
                fee = btc_to_sat(self.fee_btc.get())
                rate = fee / vsize
            if fee > 200000:
                raise ValueError(f'Fee {fee / 100000000.0:.8f} BTC exceeds hard limit (0.005 BTC)!\n手续费极度异常！已超过保护硬限制，交易被强制拦截！')
            elif fee > 20000:
                if not messagebox.askyesno('High Fee Warning / 高额手续费警告', f'⚠️ The Miner Fee is unusually high: {fee / 100000000.0:.8f} BTC!\n矿工费异常偏高，确定要继续吗？', default=messagebox.NO):
                    return
            total_need = send_v + fee
            diff = total_in - total_need
            dust_notice = ''
            if diff < 0:
                self.summary_lbl.config(text=f'❌ Insufficient Funds / 余额不足！Shortage: {abs(diff) / 100000000.0:.8f} BTC', fg='red', bg='#ffebee')
                raise ValueError(f'Balance too low / 资金不足，差额: {abs(diff) / 100000000.0:.8f} BTC')
            elif 0 < diff < 546:
                fee += diff
                diff = 0
                dust_notice = '\n  ⚠️ Dust change < 546 sats merged into fee / 极小找零已自动并入矿工费'
            summary = f'【Review / 核算】\n  Total Inputs / 总可用资产: {total_in / 100000000.0:.8f} BTC\n  Total Spending / 拟转出支出: {send_v / 100000000.0:.8f} BTC (Fee/费: {fee / 100000000.0:.8f} BTC){dust_notice}\n  ✅ Status: OK / 资金充足. Change back / 拟找零: {diff / 100000000.0:.8f} BTC'
            self.summary_lbl.config(text=summary, fg='#1b5e20', bg='#e8f5e9')
            confirm_msg = f'Please verify details before signing / 签名前请仔细核对:\n\n🚀 Send / 转出金额: {send_v / 100000000.0:.8f} BTC\n🎯 To / 接收地址:\n{self.to_addr.get()}\n\n🏠 Change / 找零金额: {diff / 100000000.0:.8f} BTC\n⛏️ Fee / 矿工费: {fee / 100000000.0:.8f} BTC\n\nProceed to generate signature? / 确认生成签名？'
            if not messagebox.askyesno('Final Confirmation / 最终确认', confirm_msg):
                return
            outputs = [(send_v, script_to)]
            if diff >= 546:
                outputs.append((diff, script_chg))
            raw = sign_multisig_tx(in_data, outputs)
            self.raw_out.delete('1.0', tk.END)
            self.raw_out.insert(tk.END, raw)
            detail = f'✅ Signed Successfully / 签名成功!\n\n🚀 Send / 转出: {send_v / 100000000.0:.8f} BTC\n🎯 To / 接收: {self.to_addr.get()}\n----------------------------------------------------\n⛏️ Fee Rate / 费率: {rate:.2f} sat/vB | Fee / 费用: {fee / 100000000.0:.8f} BTC\n📦 Size / 体积: {vsize} vB\n💰 Change / 找零: {max(0, diff) / 100000000.0:.8f} BTC\n🏠 Change Addr / 找零地址: {chg_addr}'
            self.show_qr(raw, detail)
        except ValueError as e:
            messagebox.showerror('Validation Error / 数据验证错误', str(e))
        except Exception as e:
            messagebox.showerror('Error / 系统异常', f'Uncaught Error: {str(e)}')

    def show_qr(self, data, details):
        global qr_win
        if qr_win is not None and qr_win.winfo_exists():
            for w in qr_win.winfo_children():
                w.destroy()
            qr_win.lift()
        else:
            qr_win = tk.Toplevel(self.root)
            qr_win.title('Confirmation / 签名确认单')
            qr_win.geometry('620x950')
            qr_win.configure(bg='#ffffff')
        qr = qrcode.QRCode(box_size=5)
        qr.add_data(data)
        qr.make(fit=True)
        img = ImageTk.PhotoImage(qr.make_image())
        tk.Label(qr_win, text='⚠️ Scan QR to broadcast / 请扫描二维码广播交易', fg='#d32f2f', bg='#ffffff', font=('Arial', 11, 'bold')).pack(pady=15)
        lbl = tk.Label(qr_win, image=img, bg='#ffffff')
        lbl.image = img
        lbl.pack()
        card = tk.Frame(qr_win, bg='#f9f9f9', bd=1, relief='solid')
        card.pack(padx=25, pady=20, fill='both', expand=True)
        tk.Label(card, text=details, justify='left', font=('Consolas', 10), bg='#f9f9f9').pack(padx=20, pady=20, anchor='w')
if __name__ == '__main__':
    root = tk.Tk()
    app = OfflineSignerApp(root)
    root.mainloop()
