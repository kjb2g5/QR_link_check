"""모던 보안 대시보드 스타일의 Tkinter GUI 모듈."""

import os
from queue import Empty, Queue
from threading import Thread
import tkinter as tk
from tkinter import filedialog, messagebox
import webbrowser

from qr_checker.qr_reader import QRDecoder
from qr_checker.service import LinkCheckService
from qr_checker.storage import ResultStorage


class QRLinkCheckApp:
    """QR 이미지 및 문자 링크 보안 검사기의 2단 대시보드 GUI 클래스."""

    THEME = {
        "bg": "#EEF2F6",
        "header_bg": "#0F172A",
        "header_sub": "#94A3B8",
        "card_bg": "#FFFFFF",
        "card_border": "#CBD5E1",
        "input_bg": "#F8FAFC",
        "text_main": "#0F172A",
        "text_sub": "#475569",
        "text_muted": "#64748B",
        "primary": "#0284C7",
        "primary_hover": "#0369A1",
        "secondary": "#1E293B",
        "secondary_hover": "#334155",
        "ghost_bg": "#E2E8F0",
        "ghost_hover": "#CBD5E1",
        "disabled_bg": "#CBD5E1",
        "disabled_fg": "#64748B",
    }

    STATUS_STYLES = {
        "idle": ("#F8FAFC", "#CBD5E1", "#334155", "검사 대기 중", "READY"),
        "loading": ("#EFF6FF", "#93C5FD", "#1D4ED8", "분석 진행 중...", "SCANNING"),
        "clear": ("#ECFDF5", "#6EE7B7", "#047857", "알려진 위협 정보 없음", "CLEAR"),
        "threat": ("#FEF2F2", "#FCA5A5", "#B91C1C", "위협 정보 탐지 — 주의 필요", "THREAT"),
        "error": ("#FFFBEB", "#FCD34D", "#B45309", "조회 실패 / 입력 확인", "ERROR"),
    }

    def __init__(self, root, decoder=None, service=None, storage=None):
        self.root = root
        self._decoder = decoder or QRDecoder()
        self._service = service or LinkCheckService()
        self._storage = storage or ResultStorage()

        loaded_key = self._storage.load_env_api_key()
        self._url_var = tk.StringVar()
        self._key_var = tk.StringVar(value=loaded_key)
        self._demo_var = tk.BooleanVar(value=False)
        self._show_key_var = tk.BooleanVar(value=False)
        self._file_var = tk.StringVar(value="선택된 파일 없음")

        self._meta_source = tk.StringVar(value="-")
        self._meta_time = tk.StringVar(value="-")
        self._meta_host = tk.StringVar(value="-")
        self._meta_threats = tk.StringVar(value="-")

        self._busy = False
        self._last_result = None
        self._preview_image = None
        self._events = Queue()
        self._buttons = []
        self._inputs = []

        self._setup_window()
        self._build_header()
        self._build_body()
        self._bind_events()
        self._update_key_badge()
        self._reset_result()
        self.root.after(100, self._poll_events)

    def _setup_window(self):
        self.root.title("누르기 전, 한 번 더! · QR LINK CHECK")
        self.root.geometry("1080x760")
        self.root.minsize(960, 700)
        self.root.configure(background=self.THEME["bg"])

    def _make_card(self, parent, title_text, badge_text=None):
        outer = tk.Frame(parent, bg=self.THEME["card_border"], bd=0)
        card = tk.Frame(outer, bg=self.THEME["card_bg"], padx=18, pady=15)
        card.pack(fill="both", expand=True, padx=1, pady=1)

        head = tk.Frame(card, bg=self.THEME["card_bg"])
        head.pack(fill="x", pady=(0, 10))
        tk.Label(
            head,
            text=title_text,
            font=("맑은 고딕", 11, "bold"),
            fg=self.THEME["text_main"],
            bg=self.THEME["card_bg"],
        ).pack(side="left")

        badge_label = None
        if badge_text is not None:
            badge_label = tk.Label(
                head,
                text=badge_text,
                font=("맑은 고딕", 9, "bold"),
                fg="#0369A1",
                bg="#E0F2FE",
                padx=8,
                pady=2,
            )
            badge_label.pack(side="right")

        return outer, card, badge_label

    def _make_button(self, parent, text, command, bg, hover_bg, fg="#FFFFFF", font_size=10, padx=14, pady=8):
        btn = tk.Button(
            parent,
            text=text,
            command=command,
            font=("맑은 고딕", font_size, "bold"),
            bg=bg,
            fg=fg,
            activebackground=hover_bg,
            activeforeground=fg,
            disabledforeground=self.THEME["disabled_fg"],
            relief="flat",
            bd=0,
            cursor="hand2",
            padx=padx,
            pady=pady,
        )
        btn._normal_bg = bg
        btn._hover_bg = hover_bg
        btn._normal_fg = fg

        def on_enter(_):
            if str(btn["state"]) == "normal":
                btn.configure(bg=hover_bg)

        def on_leave(_):
            if str(btn["state"]) == "normal":
                btn.configure(bg=bg)

        btn.bind("<Enter>", on_enter)
        btn.bind("<Leave>", on_leave)
        return btn

    def _build_header(self):
        header = tk.Frame(self.root, bg=self.THEME["header_bg"], padx=26, pady=16)
        header.pack(fill="x")

        left = tk.Frame(header, bg=self.THEME["header_bg"])
        left.pack(side="left")

        title_row = tk.Frame(left, bg=self.THEME["header_bg"])
        title_row.pack(anchor="w")
        tk.Label(
            title_row,
            text="QR LINK CHECK",
            font=("맑은 고딕", 10, "bold"),
            fg="#0F172A",
            bg="#38BDF8",
            padx=8,
            pady=2,
        ).pack(side="left", padx=(0, 10))
        tk.Label(
            title_row,
            text="누르기 전, 한 번 더!",
            font=("맑은 고딕", 18, "bold"),
            fg="#FFFFFF",
            bg=self.THEME["header_bg"],
        ).pack(side="left")

        tk.Label(
            left,
            text="QR 이미지와 문자 링크를 직접 접속하지 않고 Google Safe Browsing으로 사전 검사합니다.",
            font=("맑은 고딕", 9),
            fg=self.THEME["header_sub"],
            bg=self.THEME["header_bg"],
        ).pack(anchor="w", pady=(4, 0))

        right = tk.Frame(header, bg=self.THEME["header_bg"])
        right.pack(side="right", anchor="center")

        self._mode_check = tk.Checkbutton(
            right,
            text=" 시연 모드 (오프라인 가상 응답)",
            variable=self._demo_var,
            command=self._on_mode_change,
            font=("맑은 고딕", 10, "bold"),
            fg="#E2E8F0",
            bg=self.THEME["header_bg"],
            activebackground=self.THEME["header_bg"],
            activeforeground="#FFFFFF",
            selectcolor="#1E293B",
            cursor="hand2",
            bd=0,
        )
        self._mode_check.pack(side="left", padx=(0, 14))

        info_btn = self._make_button(
            right,
            "Google 보안 안내",
            self.on_open_google_info,
            bg="#1E293B",
            hover_bg="#334155",
            fg="#E2E8F0",
            font_size=9,
            padx=12,
            pady=6,
        )
        info_btn.pack(side="left")

    def _build_body(self):
        container = tk.Frame(self.root, bg=self.THEME["bg"], padx=22, pady=18)
        container.pack(fill="both", expand=True)
        container.columnconfigure(0, weight=5, uniform="col")
        container.columnconfigure(1, weight=6, uniform="col")
        container.rowconfigure(0, weight=1)

        left_col = tk.Frame(container, bg=self.THEME["bg"])
        left_col.grid(row=0, column=0, sticky="nsew", padx=(0, 10))

        right_col = tk.Frame(container, bg=self.THEME["bg"])
        right_col.grid(row=0, column=1, sticky="nsew", padx=(10, 0))

        self._build_left_cards(left_col)
        self._build_right_card(right_col)

    def _build_left_cards(self, parent):
        api_outer, api_card, self._key_badge = self._make_card(parent, "1. API 인증 설정", "키 확인")
        api_outer.pack(fill="x", pady=(0, 12))

        key_row = tk.Frame(api_card, bg=self.THEME["card_bg"])
        key_row.pack(fill="x")

        self._key_entry = tk.Entry(
            key_row,
            textvariable=self._key_var,
            show="•",
            font=("맑은 고딕", 10),
            bg=self.THEME["input_bg"],
            fg=self.THEME["text_main"],
            relief="solid",
            bd=1,
            highlightthickness=0,
        )
        self._key_entry.pack(side="left", fill="x", expand=True, ipady=6, padx=(0, 8))

        self._toggle_key_btn = self._make_button(
            key_row,
            "보기",
            self._toggle_key_visibility,
            bg=self.THEME["ghost_bg"],
            hover_bg=self.THEME["ghost_hover"],
            fg=self.THEME["text_main"],
            font_size=9,
            padx=10,
            pady=5,
        )
        self._toggle_key_btn.pack(side="right")

        tk.Label(
            api_card,
            text=".env 또는 환경 변수에 키가 있으면 자동 로드됩니다. (결과 저장 시 제외)",
            font=("맑은 고딕", 8),
            fg=self.THEME["text_muted"],
            bg=self.THEME["card_bg"],
        ).pack(anchor="w", pady=(6, 0))

        qr_outer, qr_card, _ = self._make_card(parent, "2. QR 이미지 스캔", "OpenCV")
        qr_outer.pack(fill="x", pady=(0, 12))

        preview_wrap = tk.Frame(qr_card, bg="#E2E8F0", bd=0)
        preview_wrap.pack(fill="x", pady=(0, 10))
        self._preview_box = tk.Label(
            preview_wrap,
            text="QR 이미지를 선택하면\n여기에 미리보기가 표시됩니다",
            font=("맑은 고딕", 9),
            fg=self.THEME["text_muted"],
            bg=self.THEME["input_bg"],
            height=8,
            justify="center",
        )
        self._preview_box.pack(fill="both", expand=True, padx=1, pady=1)

        qr_footer = tk.Frame(qr_card, bg=self.THEME["card_bg"])
        qr_footer.pack(fill="x")

        self._image_button = self._make_button(
            qr_footer,
            "QR 이미지 선택",
            self.on_choose_image,
            bg=self.THEME["secondary"],
            hover_bg=self.THEME["secondary_hover"],
            fg="#FFFFFF",
            font_size=10,
            padx=14,
            pady=7,
        )
        self._image_button.pack(side="left")

        tk.Label(
            qr_footer,
            textvariable=self._file_var,
            font=("맑은 고딕", 9),
            fg=self.THEME["text_sub"],
            bg=self.THEME["card_bg"],
            anchor="w",
        ).pack(side="left", fill="x", expand=True, padx=(10, 0))

        url_outer, url_card, _ = self._make_card(parent, "3. 검사 대상 URL", "직접 입력 가능")
        url_outer.pack(fill="both", expand=True)

        self._url_entry = tk.Entry(
            url_card,
            textvariable=self._url_var,
            font=("맑은 고딕", 11),
            bg=self.THEME["input_bg"],
            fg=self.THEME["text_main"],
            relief="solid",
            bd=1,
            highlightthickness=0,
        )
        self._url_entry.pack(fill="x", ipady=7, pady=(0, 8))

        tk.Label(
            url_card,
            text="• 문자·카톡으로 받은 의심 링크를 붙여 넣고 Enter 또는 조회 버튼을 누르세요.\n"
                 "• 실제 조회 시 대상 사이트에 접속하지 않고 Google API로만 대조합니다.",
            font=("맑은 고딕", 8),
            fg=self.THEME["text_muted"],
            bg=self.THEME["card_bg"],
            justify="left",
        ).pack(anchor="w", pady=(0, 12))

        action_row = tk.Frame(url_card, bg=self.THEME["card_bg"])
        action_row.pack(fill="x")

        self._query_button = self._make_button(
            action_row,
            "위협 정보 조회하기",
            self.on_query,
            bg=self.THEME["primary"],
            hover_bg=self.THEME["primary_hover"],
            fg="#FFFFFF",
            font_size=11,
            padx=18,
            pady=10,
        )
        self._query_button.pack(side="left", fill="x", expand=True, padx=(0, 8))

        self._clear_button = self._make_button(
            action_row,
            "초기화",
            self.on_clear_all,
            bg=self.THEME["ghost_bg"],
            hover_bg=self.THEME["ghost_hover"],
            fg=self.THEME["text_main"],
            font_size=10,
            padx=14,
            pady=10,
        )
        self._clear_button.pack(side="right")

        self._inputs = [self._mode_check, self._key_entry, self._url_entry]
        self._buttons = [self._toggle_key_btn, self._image_button, self._query_button, self._clear_button]

    def _build_right_card(self, parent):
        res_outer, res_card, _ = self._make_card(parent, "보안 검사 리포트")
        res_outer.pack(fill="both", expand=True)

        self._banner_border = tk.Frame(res_card, bg="#CBD5E1")
        self._banner_border.pack(fill="x", pady=(0, 12))
        self._banner = tk.Frame(self._banner_border, bg="#F8FAFC", padx=16, pady=14)
        self._banner.pack(fill="x", padx=1, pady=1)

        top_status = tk.Frame(self._banner, bg="#F8FAFC")
        top_status.pack(fill="x")
        self._status_pill = tk.Label(
            top_status,
            text="READY",
            font=("맑은 고딕", 8, "bold"),
            fg="#FFFFFF",
            bg="#475569",
            padx=8,
            pady=2,
        )
        self._status_pill.pack(side="left")

        self._title_label = tk.Label(
            self._banner,
            text="검사 대기 중",
            font=("맑은 고딕", 15, "bold"),
            fg="#334155",
            bg="#F8FAFC",
            anchor="w",
        )
        self._title_label.pack(fill="x", pady=(8, 0))
        self._banner_top = top_status

        meta_grid = tk.Frame(res_card, bg=self.THEME["card_bg"])
        meta_grid.pack(fill="x", pady=(0, 12))
        meta_grid.columnconfigure(0, weight=1, uniform="meta")
        meta_grid.columnconfigure(1, weight=1, uniform="meta")

        meta_items = [
            (0, 0, "결과 출처", self._meta_source),
            (0, 1, "조회 시각", self._meta_time),
            (1, 0, "실제 호스트명", self._meta_host),
            (1, 1, "탐지 위협 유형", self._meta_threats),
        ]
        for row, col, label_text, var in meta_items:
            box = tk.Frame(meta_grid, bg=self.THEME["input_bg"], padx=10, pady=8, relief="solid", bd=1)
            box.grid(row=row, column=col, sticky="ew", padx=(0 if col == 0 else 5, 5 if col == 0 else 0), pady=4)
            tk.Label(
                box,
                text=label_text,
                font=("맑은 고딕", 8, "bold"),
                fg=self.THEME["text_muted"],
                bg=self.THEME["input_bg"],
            ).pack(anchor="w")
            tk.Label(
                box,
                textvariable=var,
                font=("맑은 고딕", 9, "bold"),
                fg=self.THEME["text_main"],
                bg=self.THEME["input_bg"],
                anchor="w",
            ).pack(fill="x", pady=(2, 0))

        tk.Label(
            res_card,
            text="상세 안내 및 주의사항",
            font=("맑은 고딕", 9, "bold"),
            fg=self.THEME["text_sub"],
            bg=self.THEME["card_bg"],
        ).pack(anchor="w", pady=(2, 6))

        detail_wrap = tk.Frame(res_card, bg="#CBD5E1")
        detail_wrap.pack(fill="both", expand=True)
        self._details_text = tk.Text(
            detail_wrap,
            wrap="word",
            font=("맑은 고딕", 10),
            bg="#FFFFFF",
            fg=self.THEME["text_main"],
            relief="flat",
            padx=12,
            pady=10,
            spacing1=3,
            spacing2=2,
        )
        self._details_text.pack(fill="both", expand=True, padx=1, pady=1)

        footer = tk.Frame(res_card, bg=self.THEME["card_bg"])
        footer.pack(fill="x", pady=(12, 0))

        self._save_button = self._make_button(
            footer,
            "결과 JSON 저장",
            self.on_save,
            bg="#0F766E",
            hover_bg="#115E59",
            fg="#FFFFFF",
            font_size=10,
            padx=16,
            pady=8,
        )
        self._save_button.pack(side="left")

        tk.Label(
            footer,
            text="오탐·미탐 가능성 존재 · 단축 URL 최종 목적지 미추적",
            font=("맑은 고딕", 8),
            fg=self.THEME["text_muted"],
            bg=self.THEME["card_bg"],
        ).pack(side="right")

    def _bind_events(self):
        self._url_var.trace_add("write", self._on_input_modified)
        self._key_var.trace_add("write", self._on_key_modified)
        self._url_entry.bind("<Return>", lambda _: self.on_query())

    def _on_key_modified(self, *_):
        self._update_key_badge()
        self._reset_result()

    def _on_input_modified(self, *_):
        self._reset_result()

    def _on_mode_change(self):
        self._update_key_badge()
        self._reset_result()

    def _update_key_badge(self):
        if self._demo_var.get():
            self._key_badge.configure(text="시연 모드", fg="#B45309", bg="#FEF3C7")
        elif self._key_var.get().strip():
            self._key_badge.configure(text="API 키 준비됨", fg="#047857", bg="#D1FAE5")
        else:
            self._key_badge.configure(text="API 키 미입력", fg="#475569", bg="#E2E8F0")

    def _toggle_key_visibility(self):
        visible = not self._show_key_var.get()
        self._show_key_var.set(visible)
        self._key_entry.configure(show="" if visible else "•")
        self._toggle_key_btn.configure(text="숨김" if visible else "보기")

    def _set_banner(self, status_key, custom_title=None, custom_pill=None):
        bg, border, fg, default_title, default_pill = self.STATUS_STYLES[status_key]
        self._banner_border.configure(bg=border)
        self._banner.configure(bg=bg)
        self._banner_top.configure(bg=bg)
        self._status_pill.configure(text=custom_pill or default_pill, bg=fg)
        self._title_label.configure(text=custom_title or default_title, fg=fg, bg=bg)

    def _set_button_state(self, btn, enabled):
        if enabled:
            btn.configure(state="normal", bg=btn._normal_bg, fg=btn._normal_fg, cursor="hand2")
        else:
            btn.configure(state="disabled", bg=self.THEME["disabled_bg"], fg=self.THEME["disabled_fg"], cursor="arrow")

    def _show_detail(self, text):
        self._details_text.configure(state="normal")
        self._details_text.delete("1.0", "end")
        self._details_text.insert("1.0", text)
        self._details_text.configure(state="disabled")

    def _reset_result(self, *_):
        self._last_result = None
        self._set_button_state(self._save_button, False)
        self._set_banner("idle")
        self._meta_source.set("-")
        self._meta_time.set("-")
        self._meta_host.set("-")
        self._meta_threats.set("-")
        self._show_detail(
            "1) 왼쪽에서 QR 이미지를 선택하거나 검사할 URL을 직접 입력하세요.\n"
            "2) [위협 정보 조회하기] 버튼을 누르면 결과를 이곳에 표시합니다.\n\n"
            "• API 키 없이 테스트하려면 우측 상단의 [시연 모드]를 체크하세요."
        )

    def _set_busy(self, busy):
        self._busy = busy
        input_state = "disabled" if busy else "normal"
        for widget in self._inputs:
            widget.configure(state=input_state)
        for btn in self._buttons:
            self._set_button_state(btn, not busy)
        self._set_button_state(self._save_button, False)

    def _run_worker(self, kind, values):
        # 작업 스레드에서는 Tkinter 위젯에 직접 접근하지 않고 큐로만 결과 전달
        try:
            if kind == "qr":
                text = self._decoder.decode(values[0])
                preview_ppm = None
                try:
                    preview_ppm = self._decoder.load_preview_ppm(values[0])
                except Exception:
                    preview_ppm = None
                self._events.put(("qr", (text, preview_ppm), None))
            else:
                answer = self._service.check(*values)
                self._events.put(("check", answer, None))
        except (OSError, ValueError) as error:
            self._events.put((kind, None, str(error)))
        except Exception:
            self._events.put((kind, None, "처리 중 오류가 발생했습니다. 입력과 실행 환경을 확인하세요."))

    def _start_task(self, kind, values):
        self._reset_result()
        self._set_busy(True)
        loading_msg = "QR 이미지를 분석하는 중입니다..." if kind == "qr" else "Google 위협 정보를 조회하는 중입니다..."
        self._set_banner("loading", custom_title=loading_msg)
        Thread(target=self._run_worker, args=(kind, values), daemon=True).start()

    def on_choose_image(self):
        path = filedialog.askopenfilename(
            title="QR 이미지 선택",
            filetypes=[("이미지", "*.png *.jpg *.jpeg *.bmp *.webp"), ("모든 파일", "*.*")],
        )
        if path:
            self._url_var.set("")
            self._file_var.set(os.path.basename(path))
            self._preview_image = None
            self._preview_box.configure(image="", text="QR 이미지를 읽는 중...", height=8)
            self._start_task("qr", (path,))

    def on_query(self):
        if self._busy:
            return
        self._start_task("check", (self._url_var.get(), self._key_var.get(), self._demo_var.get()))

    def on_clear_all(self):
        self._url_var.set("")
        self._file_var.set("선택된 파일 없음")
        self._preview_image = None
        self._preview_box.configure(
            image="",
            text="QR 이미지를 선택하면\n여기에 미리보기가 표시됩니다",
            height=8,
        )
        self._reset_result()

    def on_save(self):
        if self._last_result is None:
            return
        path = filedialog.asksaveasfilename(
            title="조회 당시 결과 저장",
            defaultextension=".json",
            initialfile="qr_result.json",
            filetypes=[("JSON", "*.json")],
        )
        if path:
            try:
                self._storage.save(path, self._last_result)
                messagebox.showinfo("저장 완료", "조회 당시 결과를 JSON 파일로 저장했습니다.")
            except OSError:
                messagebox.showerror("저장 실패", "저장 위치와 쓰기 권한을 확인하세요.")

    def on_open_google_info(self):
        webbrowser.open("https://safebrowsing.google.com/")

    def _format_detail_text(self, answer, is_demo):
        lines = [f"조회 주소: {answer['url']}"]
        if answer["threats"]:
            lines.append("")
            lines.append("탐지된 위협 유형: " + ", ".join(answer["threats"]))
            lines.append("피싱이나 악성 프로그램 위험이 있을 수 있으므로 해당 링크에 접속하지 마세요.")
        if answer["status"] == "clear":
            lines.append("")
            lines.append("Google 조회 대상 목록에서 일치하는 위협 항목을 찾지 못했습니다.")
            lines.append("단, 신규 악성 사이트나 미탐 가능성이 있으므로 절대적인 안전 보장은 아닙니다.")
        elif answer["status"] == "error":
            lines.append("")
            lines.append("사유: " + answer["message"])
            lines.append("조회를 완료하지 못했습니다. 위협 없음으로 해석하지 마세요.")

        if is_demo:
            lines.append("")
            lines.append("[안내] 오프라인 시연 모드의 고정 가상 응답이며 Google의 실제 판정이 아닙니다.")
        elif answer["status"] == "threat":
            lines.append("")
            lines.append("Advisory provided by Google (https://safebrowsing.google.com/)")
        return "\n".join(lines)

    def _poll_events(self):
        try:
            kind, payload, error = self._events.get_nowait()
        except Empty:
            self.root.after(100, self._poll_events)
            return

        self._set_busy(False)
        if error:
            self._set_banner("error", custom_title="처리 실패")
            self._show_detail(error)
            if kind == "qr":
                self._preview_image = None
                self._preview_box.configure(image="", text="QR 인식 실패", height=8)
        elif kind == "qr":
            text, preview_ppm = payload
            self._url_var.set(text)
            if preview_ppm:
                try:
                    self._preview_image = tk.PhotoImage(data=preview_ppm)
                    self._preview_box.configure(image=self._preview_image, text="", height=154)
                except tk.TclError:
                    self._preview_image = None
            self._set_banner("idle", custom_title="QR 추출 완료 · 조회 대기 중", custom_pill="DECODED")
            self._show_detail(
                f"추출된 문자열:\n{text}\n\n"
                "내용을 확인한 뒤 [위협 정보 조회하기] 버튼을 눌러 보안 검사를 진행하세요."
            )
        else:
            answer = payload
            self._last_result = answer
            is_demo = "시연" in answer["source"]
            prefix = "[시연] " if is_demo else ""
            self._set_banner(answer["status"], custom_title=prefix + answer["message"])
            self._meta_source.set(answer["source"])
            self._meta_time.set(answer["checked_at"])
            self._meta_host.set(answer["host"] or "-")
            self._meta_threats.set(", ".join(answer["threats"]) if answer["threats"] else "없음")
            self._show_detail(self._format_detail_text(answer, is_demo))
            self._set_button_state(self._save_button, True)

        self.root.after(100, self._poll_events)

    def run(self):
        self.root.mainloop()
