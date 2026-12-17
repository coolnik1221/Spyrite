"""Desktop GUI (tkinter, ships with Python on Windows).  Run:  python -m spyrite.gui"""
import os, queue, threading, traceback
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from . import core, __version__


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Spyrite %s: Tales of Xillia PS3 save -> PC Remastered" % __version__)
        self.geometry("820x620")
        self.q = queue.Queue()
        self.v = {k: tk.StringVar() for k in ("install", "saved", "out")}
        self.v["install"].set(core.guess_install())
        self.v["saved"].set(core.guess_save_dir())
        self.v["out"].set(os.path.join(core.ROOT, "output"))
        self.ps3, self._files = [], None
        self._build()
        self._keys_label()
        self.after(100, self._drain)

    # ---------- layout ----------
    def _row(self, r, label, key, browse, extra=None):
        ttk.Label(self.frm, text=label).grid(row=r, column=0, sticky="w", pady=3)
        ttk.Entry(self.frm, textvariable=self.v[key], width=78).grid(row=r, column=1, sticky="we", padx=4)
        ttk.Button(self.frm, text="Browse", command=browse).grid(row=r, column=2)
        if extra:
            extra.grid(row=r, column=3, padx=4)

    def _build(self):
        self.frm = ttk.Frame(self, padding=10)
        self.frm.pack(fill="both", expand=True)
        self.frm.columnconfigure(1, weight=1)
        self._row(0, "PC save folder (Steam ID)", "saved", lambda: self._dir("saved"),
                  ttk.Button(self.frm, text="Scan", command=self._scan))
        self._row(1, "1. PC game folder", "install", lambda: self._dir("install"),
                  ttk.Button(self.frm, text="Extract keys", command=self._extract))
        self.keys_lbl = ttk.Label(self.frm, text="")
        self.keys_lbl.grid(row=2, column=1, sticky="w")

        ttk.Label(self.frm, text="2. PS3 save folders (decrypted)").grid(row=3, column=0, sticky="nw", pady=3)
        self.lst = tk.Listbox(self.frm, height=4)
        self.lst.grid(row=3, column=1, sticky="we", padx=4)
        bf0 = ttk.Frame(self.frm); bf0.grid(row=3, column=2, columnspan=2, sticky="n")
        ttk.Button(bf0, text="Add", command=self._add).pack(fill="x")
        ttk.Button(bf0, text="Remove", command=self._remove).pack(fill="x")
        self._row(4, "3. Output folder", "out", lambda: self._dir("out"))

        bf = ttk.Frame(self.frm); bf.grid(row=5, column=0, columnspan=4, pady=8, sticky="w")
        ttk.Button(bf, text="4. Convert", command=self._convert).pack(side="left")
        self.inst_btn = ttk.Button(bf, text="5. Install into save folder...", command=self._install,
                                   state="disabled")
        self.inst_btn.pack(side="left", padx=8)

        self.log = tk.Text(self.frm, height=18, wrap="word")
        self.log.grid(row=6, column=0, columnspan=4, sticky="nsew")
        self.frm.rowconfigure(6, weight=1)
        self._say("Steps: extract keys once from your own PC install (needs one PC save), add one or more\n"
                  "decrypted PS3 save folders, Convert. Each save goes into the next free slot.\n"
                  "Install is optional and always makes a zip backup of the save folder first.\n")

    # ---------- helpers ----------
    def _say(self, s):
        self.log.insert("end", s + ("" if s.endswith("\n") else "\n")); self.log.see("end")

    def _drain(self):
        try:
            while True:
                self._say(self.q.get_nowait())
        except queue.Empty:
            pass
        self.after(100, self._drain)

    def _dir(self, key):
        d = filedialog.askdirectory(initialdir=core.expand(self.v[key].get()) or None)
        if d:
            self.v[key].set(d)

    def _add(self):
        d = filedialog.askdirectory(title="Decrypted PS3 save folder (for example BLUS31006_SAVE1_001)")
        if d and d not in self.ps3:
            self.ps3.append(d); self.lst.insert("end", d)

    def _remove(self):
        for i in reversed(self.lst.curselection()):
            self.lst.delete(i); del self.ps3[i]

    def _keys_label(self):
        self.keys_lbl.config(text="keys: found (from your install)" if core.load_password()
                             else "keys: not extracted yet")

    def _run(self, fn, done=None):
        def work():
            try:
                r = fn()
                if done:
                    self.after(0, lambda: done(r))
            except Exception as e:
                self.q.put("ERROR: %s" % e)
                self.q.put(traceback.format_exc(limit=2))
        threading.Thread(target=work, daemon=True).start()

    # ---------- actions ----------
    def _extract(self):
        g, s = self.v["install"].get(), self.v["saved"].get()
        self._run(lambda: core.extract_keys(g, s, log=self.q.put), lambda p: self._keys_label())

    def _scan(self):
        s = self.v["saved"].get()

        def done(r):
            bundle, tpl, tname, free, used = r
            self._say("template: %s" % tname)
            self._say("slots in use: %s" % (used or "none"))
            self._say("free slots: %s" % (free[:10] or "none"))
        self._run(lambda: core.scan(s), done)

    def _convert(self):
        if not self.ps3:
            self._say("Add at least one PS3 save folder."); return
        args = (list(self.ps3), self.v["saved"].get(), self.v["out"].get())

        def done(files):
            self._files = files
            self.inst_btn.config(state="normal")
            self._say("Done. Copy the files from the output folder yourself, or use Install.")
        self._run(lambda: core.convert(*args, log=self.q.put), done)

    def _install(self):
        if not self._files:
            return
        saved = core.expand(self.v["saved"].get())
        if not messagebox.askyesno("Install", "Back up the whole save folder to a zip, then copy\n%s\ninto\n%s?"
                                   "\n\nClose the game first." % (", ".join(self._files), saved)):
            return
        out = self.v["out"].get()
        self._run(lambda: core.install(out, saved, self._files, log=self.q.put), lambda z: self._scan())


def main():
    App().mainloop()


if __name__ == "__main__":
    main()
