from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
import threading
import converter


class AppUI(App):
    def build(self):
        layout = BoxLayout(orientation="vertical")

        self.label = Label(text="Ready")
        btn = Button(text="Start Conversion")

        btn.bind(on_press=self.start)

        layout.add_widget(self.label)
        layout.add_widget(btn)

        return layout

    def start(self, instance):
        self.label.text = "Running..."
        threading.Thread(target=self.run).start()

    def run(self):
        converter.run_conversion()
        self.label.text = "Done!"


AppUI().run()