"""Mouse, teclado e captura de tela reais (PyAutoGUI)."""
import ctypes
import sys
import time

import numpy as np

if sys.platform == "win32":
    # Sem isto, clique e captura usam escalas diferentes quando o Windows tem zoom
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        pass

import pyautogui  # noqa: E402
import pyperclip  # noqa: E402

pyautogui.FAILSAFE = True  # mouse no canto superior esquerdo interrompe tudo
pyautogui.PAUSE = 0.05


class Tela:
    def capturar(self):
        return np.array(pyautogui.screenshot().convert("RGB"))[:, :, ::-1].copy()

    def tamanho(self):
        return tuple(pyautogui.size())

    def clicar(self, x, y, vezes=1, intervalo=0.05):
        pyautogui.moveTo(x, y, _pause=False)
        time.sleep(0.05)
        for _ in range(vezes):
            pyautogui.click(_pause=False)
            time.sleep(intervalo)

    def arrastar(self, x, y1, y2):
        pyautogui.moveTo(x, y1, duration=0.12)
        pyautogui.dragTo(x, y2, duration=0.5, button="left")

    def afastar_mouse(self):
        """Tira o mouse de cima da lista para dicas não cobrirem o texto."""
        pyautogui.moveTo(1500, 880, _pause=False)

    def teclar(self, *teclas):
        pyautogui.hotkey(*teclas) if len(teclas) > 1 else pyautogui.press(teclas[0])

    def escrever(self, texto):
        pyautogui.write(texto, interval=0.02)

    def copiar(self):
        """Texto do campo em foco, ou None se a cópia não funcionou."""
        marca = "__vazio__"
        pyperclip.copy(marca)
        pyautogui.hotkey("ctrl", "a")
        pyautogui.hotkey("ctrl", "c")
        time.sleep(0.4)
        t = pyperclip.paste()
        return None if t == marca else t.strip()

    def dormir(self, s):
        time.sleep(s)

    def agora(self):
        return time.monotonic()
