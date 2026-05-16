import math
import time
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.clock import Clock

# Intentamos importar plyer para acceder al hardware
try:
    from plyer import accelerometer
except ImportError:
    accelerometer = None

class JumpTrackerApp(App):
    def build(self):
        # Variables de estado y umbrales de aceleración (en m/s²)
        self.is_in_air = False
        self.takeoff_time = None
        self.last_hang_time = 0.0
        self.last_height = 0.0
        
        # Umbral de caída libre (0g ~ 2.5 para dar margen de error)
        self.free_fall_threshold = 2.5
        # Umbral de impacto de aterrizaje (>1g)
        self.landing_threshold = 15.0

        # --- Interfaz de Usuario (UI) ---
        self.layout = BoxLayout(orientation='vertical', padding=20, spacing=10)
        
        self.status_label = Label(text="LISTO PARA SALTAR", font_size='30sp', bold=True)
        self.layout.add_widget(self.status_label)
        
        self.time_label = Label(text="Último salto: 0.00 s", font_size='24sp', color=(0.7, 0.7, 0.7, 1))
        self.layout.add_widget(self.time_label)
        
        self.height_label = Label(text="Altura estimada: 0.0 cm", font_size='24sp', color=(0.6, 0.2, 0.8, 1))
        self.layout.add_widget(self.height_label)

        # --- Activación del Sensor ---
        if accelerometer:
            try:
                accelerometer.enable()
                # Programamos la lectura del sensor 50 veces por segundo (50 Hz)
                Clock.schedule_interval(self.update_sensors, 1.0 / 50.0)
            except NotImplementedError:
                self.status_label.text = "Sensor no soportado en este SO"
        else:
            self.status_label.text = "Librería Plyer no instalada"

        return self.layout

    def update_sensors(self, dt):
        """Esta función se ejecuta constantemente para leer el acelerómetro."""
        if not accelerometer:
            return
            
        try:
            val = accelerometer.acceleration
            # Si el sensor aún no arroja datos, salimos de la iteración
            if not val or val == (None, None, None):
                return
            
            x, y, z = val
            
            # 1. Calcular la magnitud de aceleración en 3D
            # A = √(x² + y² + z²)
            acceleration = math.sqrt(x**2 + y**2 + z**2)
            
            # 2. Detección de Despegue (Caída libre)
            if not self.is_in_air and acceleration < self.free_fall_threshold:
                self.is_in_air = True
                self.takeoff_time = time.time()
                
                # Actualizar UI
                self.status_label.text = "¡EN EL AIRE!"
                self.status_label.color = (1, 0.8, 0, 1) # Color amarillo
                
            # 3. Detección de Aterrizaje (Pico de impacto)
            elif self.is_in_air and acceleration > self.landing_threshold:
                if self.takeoff_time:
                    landing_time = time.time()
                    hang_time = landing_time - self.takeoff_time
                    
                    # Filtramos saltos menores a 0.2s (ruido)
                    if hang_time > 0.2:
                        self.calculate_metrics(hang_time)
                
                self.is_in_air = False
                self.takeoff_time = None
                
                # Actualizar UI
                self.status_label.text = "LISTO PARA SALTAR"
                self.status_label.color = (1, 1, 1, 1) # Color blanco
                
        except Exception:
            pass # Ignoramos errores temporales de lectura

    def calculate_metrics(self, hang_time):
        """Calcula la altura alcanzada basada en el tiempo en el aire."""
        self.last_hang_time = hang_time
        g = 9.81
        
        # h = (1/8) * g * t²
        height_meters = (1.0 / 8.0) * g * (hang_time ** 2)
        self.last_height = height_meters * 100 # Convertir a cm
        
        # Actualizar los textos en pantalla
        self.time_label.text = f"Último salto: {self.last_hang_time:.2f} s"
        self.height_label.text = f"Altura estimada: {self.last_height:.1f} cm"

    def on_stop(self):
        """Se ejecuta al cerrar la app para apagar el sensor y ahorrar batería."""
        if accelerometer:
            accelerometer.disable()

if __name__ == '__main__':
    JumpTrackerApp().run()