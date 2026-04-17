from __future__ import annotations

import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from config import NormalizerConfig
from normalizer import normalize_epub


def output_paths_for(input_path: Path, output_dir: Path) -> tuple[Path, Path]:
    return output_dir / f"{input_path.stem}.normalized.epub", output_dir / f"{input_path.stem}.normalization.json"


def can_normalize(input_path: str, output_dir: str) -> bool:
    return bool(input_path.strip() and output_dir.strip())


def config_for_report(report_path: Path) -> NormalizerConfig:
    return NormalizerConfig.permissive(report_path=str(report_path))


class NormalizerApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Read2Me EPUB Normalizer")
        self.input_var = tk.StringVar()
        self.output_dir_var = tk.StringVar()
        self.status_var = tk.StringVar(value="Choose an EPUB and output directory.")
        self.normalize_button: ttk.Button
        self._build()
        self._sync_state()

    def _build(self) -> None:
        frame = ttk.Frame(self.root, padding=16)
        frame.grid(row=0, column=0, sticky="nsew")
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        frame.columnconfigure(1, weight=1)

        ttk.Label(frame, text="Input EPUB").grid(row=0, column=0, sticky="w", pady=4)
        ttk.Entry(frame, textvariable=self.input_var, state="readonly", width=64).grid(row=0, column=1, sticky="ew", padx=8, pady=4)
        ttk.Button(frame, text="Browse...", command=self.choose_epub).grid(row=0, column=2, pady=4)

        ttk.Label(frame, text="Output Directory").grid(row=1, column=0, sticky="w", pady=4)
        ttk.Entry(frame, textvariable=self.output_dir_var, state="readonly", width=64).grid(row=1, column=1, sticky="ew", padx=8, pady=4)
        ttk.Button(frame, text="Browse...", command=self.choose_output_dir).grid(row=1, column=2, pady=4)

        self.normalize_button = ttk.Button(frame, text="Normalize", command=self.normalize)
        self.normalize_button.grid(row=2, column=0, columnspan=3, sticky="ew", pady=(12, 8))

        ttk.Label(frame, textvariable=self.status_var, wraplength=620, justify="left").grid(row=3, column=0, columnspan=3, sticky="ew")

    def choose_epub(self) -> None:
        selected = filedialog.askopenfilename(title="Choose EPUB", filetypes=[("EPUB files", "*.epub"), ("All files", "*.*")])
        if selected:
            self.input_var.set(selected)
            self._sync_state()

    def choose_output_dir(self) -> None:
        selected = filedialog.askdirectory(title="Choose Output Directory")
        if selected:
            self.output_dir_var.set(selected)
            self._sync_state()

    def _sync_state(self) -> None:
        state = "normal" if can_normalize(self.input_var.get(), self.output_dir_var.get()) else "disabled"
        self.normalize_button.configure(state=state)

    def _set_busy(self, busy: bool) -> None:
        self.normalize_button.configure(state="disabled" if busy else "normal")

    def normalize(self) -> None:
        input_path = Path(self.input_var.get())
        output_dir = Path(self.output_dir_var.get())
        if not input_path.exists():
            messagebox.showerror("Input missing", "The selected EPUB does not exist.")
            return
        if not output_dir.exists() or not output_dir.is_dir():
            messagebox.showerror("Output missing", "The selected output directory does not exist.")
            return
        output_path, report_path = output_paths_for(input_path, output_dir)
        self.status_var.set("Normalizing...")
        self._set_busy(True)
        thread = threading.Thread(target=self._run_normalize, args=(input_path, output_path, report_path), daemon=True)
        thread.start()

    def _run_normalize(self, input_path: Path, output_path: Path, report_path: Path) -> None:
        try:
            result = normalize_epub(input_path, output_path, config_for_report(report_path))
            issue_counts = result.issue_counts_by_severity()
            message = (
                f"{'Success' if result.success else 'Failed'}\n"
                f"Output: {output_path}\n"
                f"Report: {report_path}\n"
                f"Issues: {issue_counts}"
            )
            self.root.after(0, self._finish, result.success, message)
        except Exception as exc:
            self.root.after(0, self._finish, False, f"Failed\n{exc!r}")

    def _finish(self, success: bool, message: str) -> None:
        self.status_var.set(message)
        self._set_busy(False)
        if success:
            messagebox.showinfo("Normalization complete", message)
        else:
            messagebox.showerror("Normalization failed", message)


def main() -> None:
    root = tk.Tk()
    NormalizerApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
