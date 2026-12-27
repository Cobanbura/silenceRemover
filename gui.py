import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import os
from queue import Empty, Queue
from threading import Thread

from core.silence_remover import (
    AUDIO_EXTENSIONS,
    VIDEO_EXTENSIONS,
    remove_silence_from_audio,
    remove_silence_from_video,
    unique_path,
)

# How often the window checks for messages from the worker thread
POLL_INTERVAL_MS = 100


class SilenceRemoverGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Silence Remover")

        # Tkinter is not thread-safe, so the worker thread never touches widgets.
        # It puts (event, *arguments) tuples here for the main thread to handle.
        self.events = Queue()

        # Main frame with padding
        main_frame = ttk.Frame(root, padding=10)
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

        # File type selection
        type_frame = ttk.LabelFrame(main_frame, text="File Type", padding=5)
        type_frame.grid(row=0, column=0, columnspan=4, sticky=(tk.W, tk.E), pady=5)

        self.file_type = tk.StringVar(value="audio")
        ttk.Radiobutton(type_frame, text="Audio", variable=self.file_type, value="audio").grid(row=0, column=0, padx=5)
        ttk.Radiobutton(type_frame, text="Video", variable=self.file_type, value="video").grid(row=0, column=1, padx=5)

        # File selection
        file_frame = ttk.LabelFrame(main_frame, text="File Selection", padding=5)
        file_frame.grid(row=1, column=0, columnspan=4, sticky=(tk.W, tk.E), pady=5)

        self.file_path = tk.StringVar()
        ttk.Entry(file_frame, textvariable=self.file_path, width=50).grid(row=0, column=0, padx=5)
        ttk.Button(file_frame, text="Browse", command=self.browse_file).grid(row=0, column=1, padx=5)

        # Parameters
        params_frame = ttk.LabelFrame(main_frame, text="Parameters", padding=5)
        params_frame.grid(row=2, column=0, columnspan=4, sticky=(tk.W, tk.E), pady=5)

        # Silence threshold
        ttk.Label(params_frame, text="Silence Threshold (dB):").grid(row=0, column=0, sticky=tk.W, padx=5, pady=2)
        self.silence_thresh = tk.StringVar(value="-50")
        ttk.Entry(params_frame, textvariable=self.silence_thresh, width=10).grid(row=0, column=1, sticky=tk.W, padx=5)

        # Minimum silence length
        ttk.Label(params_frame, text="Min Silence Length (ms):").grid(row=1, column=0, sticky=tk.W, padx=5, pady=2)
        self.min_silence_len = tk.StringVar(value="500")
        ttk.Entry(params_frame, textvariable=self.min_silence_len, width=10).grid(row=1, column=1, sticky=tk.W, padx=5)

        # Padding
        ttk.Label(params_frame, text="Padding (ms):").grid(row=2, column=0, sticky=tk.W, padx=5, pady=2)
        self.padding = tk.StringVar(value="350")
        ttk.Entry(params_frame, textvariable=self.padding, width=10).grid(row=2, column=1, sticky=tk.W, padx=5)

        # Progress
        progress_frame = ttk.LabelFrame(main_frame, text="Progress", padding=5)
        progress_frame.grid(row=3, column=0, columnspan=4, sticky=(tk.W, tk.E), pady=5)

        self.progress_var = tk.DoubleVar()
        self.progress = ttk.Progressbar(progress_frame, length=400, mode='determinate', variable=self.progress_var)
        self.progress.grid(row=0, column=0, columnspan=2, pady=2)

        self.status_var = tk.StringVar(value="Ready")
        self.status_label = ttk.Label(progress_frame, textvariable=self.status_var)
        self.status_label.grid(row=1, column=0, columnspan=2)

        # Process button
        self.process_btn = ttk.Button(main_frame, text="Process", command=self.process_file)
        self.process_btn.grid(row=4, column=0, columnspan=4, pady=5)

        # Configure grid weights
        main_frame.columnconfigure(0, weight=1)

        # Make window size adapt to contents
        self.root.update_idletasks()
        self.root.geometry('')

    def browse_file(self):
        if self.file_type.get() == "audio":
            label, extensions = "Audio Files", AUDIO_EXTENSIONS
        else:
            label, extensions = "Video Files", VIDEO_EXTENSIONS
        patterns = " ".join(f"*{extension}" for extension in extensions)
        filename = filedialog.askopenfilename(filetypes=[(label, patterns)])
        if filename:
            self.file_path.set(filename)

    def update_status(self, message, progress):
        self.status_var.set(message)
        self.progress_var.set(progress)

    def process_file(self):
        input_file = self.file_path.get().strip()
        if not os.path.isfile(input_file):
            messagebox.showerror("Error", "Please select an existing file first")
            return

        is_audio = self.file_type.get() == "audio"
        extensions = AUDIO_EXTENSIONS if is_audio else VIDEO_EXTENSIONS
        if not input_file.lower().endswith(extensions):
            messagebox.showerror(
                "Error",
                f"Unsupported {self.file_type.get()} file. "
                f"Supported formats: {', '.join(extensions)}",
            )
            return

        try:
            min_silence_len = int(self.min_silence_len.get())
            silence_thresh = int(self.silence_thresh.get())
            padding = int(self.padding.get())
        except ValueError:
            messagebox.showerror("Error", "All parameters must be whole numbers")
            return

        self.process_btn.state(['disabled'])
        Thread(
            target=self._process_file_thread,
            args=(is_audio, input_file, min_silence_len, silence_thresh, padding),
            daemon=True,
        ).start()
        self._poll_events()

    def _process_file_thread(self, is_audio, input_file, *parameters):
        def on_status(message, progress):
            self.events.put(("status", message, progress))

        try:
            base, extension = os.path.splitext(input_file)
            output_path = unique_path(f"{base}_processed{extension}")
            if is_audio:
                remove_silence_from_audio(
                    input_file, output_path, *parameters, on_status=on_status
                )
            else:
                # The packaged app has no console, so moviepy must not print progress
                remove_silence_from_video(
                    input_file, output_path, *parameters, on_status=on_status, logger=None
                )
            self.events.put(("done", output_path))
        except Exception as error:
            self.events.put(("error", str(error)))

    def _poll_events(self):
        """Handle worker messages on the main thread until processing ends."""
        while True:
            try:
                event, *arguments = self.events.get_nowait()
            except Empty:
                self.root.after(POLL_INTERVAL_MS, self._poll_events)
                return

            if event == "status":
                self.update_status(*arguments)
                continue

            self.process_btn.state(['!disabled'])
            if event == "done":
                self.update_status("Processing complete!", 100)
                messagebox.showinfo("Success", f"Processed file saved to:\n{arguments[0]}")
            else:
                self.update_status("Processing failed", 0)
                messagebox.showerror("Error", arguments[0])
            return


if __name__ == "__main__":
    root = tk.Tk()
    app = SilenceRemoverGUI(root)
    root.mainloop()
