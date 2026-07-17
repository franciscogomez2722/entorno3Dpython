from direct.task import Task
from direct.gui.DirectGui import DirectWaitBar, OnscreenText
import numpy as np
from panda3d.core import TextNode
from panda3d.core import Vec3, Vec4, ClockObject
import os
import csv
import time

globalClock = ClockObject.getGlobalClock()

class WeakAgent:
    def __init__(self, render, loader, taskMgr, happy, apples, agent, speed=0.3):
        """Inicializa al agente debil, su modelo y comportamiento."""
        self.render = render
        self.loader = loader
        self.taskMgr = taskMgr
        self.happy = happy
        self.apples = apples
        self.agent = agent

        # Variable global que representa el nivel/urgencia de ayuda
        self.need_help = 0
        # Contador de esferas entregadas a la vaca
        self.productivity = 0
        
        # -------------------------------
        # Modelo principal del agente debil
        # -------------------------------
        self.model = self.loader.loadModel("models/smiley")
        self.model.reparentTo(self.render)

        self.model.clearTexture()   # quita la textura amarilla del smiley
        self.model.clearMaterial()  # opcional, por si trae material
        self.model.setColor(Vec4(1, 0.4, 0, 1))  #
        self.model.setScale(0.15)
        self.model.setPos(1, 5, 0.3)

        # -------------------------------
        # Movimiento
        # -------------------------------
        self.speed = speed # unidades por segundo
        self.target_pos = None

        #--------------------------------
        #Registro de logs
        #-------------------------------

        self.start_time = time.time()
        self.last_need_help = -1

        self.urgency_file = "logs/urgency_changes.csv"

        os.makedirs("logs", exist_ok=True)

        if not os.path.exists(self.urgency_file):
            with open(self.urgency_file, "w", newline="") as f:
                writer = csv.writer(f)
                writer.writerow(["time", "source", "urgency"])

        # -------------------------------
        # Vida
        # -------------------------------
        self.health = 100
        
        # -------------------------------
        # Rango visual del agente debil
        # -------------------------------
        self.range_visual = self.loader.loadModel("models/smiley")
        self.range_visual.reparentTo(self.model)
        self.range_visual.setScale(6)  # radio de detección
        self.range_visual.setColor(0, 0, 0, 0.2)
        self.range_visual.setTransparency(True)

        # Barra de vida (rosa)
        self.health_bar = DirectWaitBar(
            text="Life",
            value=self.health,
            range=100,
            pos=(0.8, 0, -0.85),
            scale=0.3,
            barColor=(1, 0, 0.5, 1)
        )
        # Texto del porcentaje de vida
        self.health_text = OnscreenText(
            text=f"{int(self.health)}%",
            pos=(0.48, -0.86),  # ajusta según donde quieras
            scale=0.05,
            fg=Vec4(0,0,0,1),
            align=TextNode.A_right,
            mayChange=True
        )

        # --------------------------------
        # Inventario (solo una manzana)
        # --------------------------------
        self.inventory = []
        self.max_inventory = 1

        # Texto para mostrar inventario (esquina inferior derecha)
        self.inventory_text = OnscreenText(
            text="Inventario: 0/1",
            pos=(0.85, -0.93),
            scale=0.05,
            fg=(0, 0, 1, 1),  # Azul
            align=TextNode.A_right,
            mayChange=True
        )

        # -------------------------------
        # Tarea de comportamiento
        # -------------------------------
        self.taskMgr.add(self.health_task, "health_task")
        self.taskMgr.add(self.spheres_task, "spheres_task")
        self.taskMgr.add(self.weak_agent_behavior_task, "weak_agent_behavior_task")

    # -------------------------------
    # Comportamiento del agente debil
    # -------------------------------
    def health_task(self, task):
        """Se reduce la vida lentamente (1/segundo)."""
        dt = globalClock.getDt()

        # Baja 1 puntos de vida por segundo
        if self.health > 30:
            self.update_health(-0.75 * dt)
        # si queda menos de 30% se reduce a la mitad por estado inmovil
        elif self.health > 0:
            self.update_health(-0.25 * dt)

        return Task.cont
    
    def spheres_task(self, task):
        """Verifica si el agente se acerca a una manzana, para consumirla o guardarla"""
        agent_pos = self.model.getPos()

        for apple in self.apples[:]:
            distance = (apple.getPos() - agent_pos).length()

            # Si esta cerca de una manzana
            if distance < 0.6:
                color = apple.getColor()

                # Manzana rosa → recupera vida
                if color.almostEqual(Vec4(1, 0, 0.5, 1), 0.1):
                    scale = apple.getScale().x
                    if scale > 0.05:
                        apple.setScale(scale - 0.005)
                    else:
                        apple.removeNode()
                        self.apples.remove(apple)
                        self.update_health(+40) # cuanto gana?
                
                # Manzana amarilla → la guarda en el inventario
                elif color.almostEqual(Vec4(1, 1, 0, 1), 0.1):
                    self.collect_ball(apple, self.apples, "yellow")
                    # Eliminar tarea move_to_target para evitar movimientos en competencia
                    self.remove_target()

        return Task.cont

    def weak_agent_behavior_task(self, task):
        """Controla el comportamiento del agente debil: Busca esferas amarillas, para entregarlas a happy."""
        dt = globalClock.getDt()
        agent_pos = self.model.getPos()
        main_agent_pos = self.agent.model.getPos()

        # Calcular dirección hacia el agente
        direction = main_agent_pos - agent_pos
        # Calcular distancia hacia el agente
        distance = direction.length()

        # Si el nivel de urgencia es menor a 2 puede hacer tareas
        if self.need_help <= 1 and not self.target_pos:
            # Si hay manzanas en el inventario, llevarlas a happy
            if len(self.inventory) > 0:
                self.feedHappy()
            else:
                # Buscar una manzana amarilla y moverse hacia ella
                for apple in self.apples[:]:
                    color = apple.getColor()
                    if color.almostEqual(Vec4(1, 1, 0, 1), 0.1):
                        apple_pos = apple.getPos()
                        self.move_to_target(apple_pos.x, apple_pos.y, apple_pos.z)
                        break
        # Si necesita ayuda (nivel 2), se intenta acercar al agente principal
        elif self.need_help == 2 and distance > 0.5:
            # Eliminar tarea move_to_target para evitar movimientos en competencia
            self.remove_target()

            direction.normalize()
            agent_pos += direction * self.speed * dt
            self.model.setPos(agent_pos)
            
            # Apuntar hacia el agente
            angle = np.degrees(np.arctan2(direction.getX(), direction.getY()))
            self.model.setH(angle)

        # Si está cerca, informar al agente el estado/urgencia de need_help
        if distance <= 1.3:
            # print(f'health {self.health}, urgency level {self.need_help}')
            self.agent.update_urgency(self.need_help)
            self.agent.update_productivity(self.productivity)

        return Task.cont
    
    def update_health(self, amount):
        """Ajusta la vida del agente"""
        # Detectar muerte
        if self.health <= 1:
            self.model.setColor(0.2, 0.2, 0.2, 1)

        self.health = max(0, min(100, self.health + amount))

        # Actualiza el nivel de urgencia de ayuda
        if self.health <= 30:
            self.need_help = 3
        elif self.health <= 50:
            self.need_help = 2
        elif self.health <= 70:
            self.need_help = 1
        else:
            self.need_help = 0


        # Registrar únicamente cuando cambia el nivel de urgencia
        if self.need_help != self.last_need_help:

            elapsed = time.time() - self.start_time

            with open(self.urgency_file, "a", newline="") as f:
                writer = csv.writer(f)
                writer.writerow([
                    round(elapsed,2),
                    "WEAK_AGENT",
                    self.need_help
                ])

            self.last_need_help = self.need_help

        # Actualizar barra de vida
        self.health_bar["value"] = self.health
        self.health_text.setText(f"{int(self.health)}%")

    def drop_yellow_ball(self):
        """Suelta la bola amarilla del inventario frente al agente."""
        if len(self.inventory) > 0:
            ball_data = self.inventory.pop()
            self.update_inventory_text()

            # Crear bola amarilla y colocarla en el mundo
            ball = self.loader.loadModel("models/smiley")
            ball.reparentTo(self.render)
            ball.setColor(ball_data["color"])
            ball.setScale(ball_data["scale"])

            # Posición frente al agente
            agent_pos = self.model.getPos()
            forward = self.model.getQuat().getForward()
            drop_pos = agent_pos + forward * 1.0
            ball.setPos(drop_pos)

            self.productivity += 1
            print("Bola amarilla dropeada")
            return ball  # para que el entorno pueda agregarla a la lista global si quiere
        else:
            print("No hay bolas amarillas en el inventario")
            return None
    
    def collect_ball(self, apple, apples_list, color_name):
        """Agrega una bola al inventario si hay espacio, según su color."""
        if len(self.inventory) < self.max_inventory:
            # Guarda color y escala de la bola
            if color_name == "yellow":
                color = Vec4(1, 1, 0, 1)

            self.inventory.append({"color": color, "scale": apple.getScale().x})

            # Quita la bola del mundo
            apple.removeNode()
            apples_list.remove(apple)
            self.update_inventory_text()
            print(f"Manzana {color_name} recogida")
        else:
            print(f"Inventario lleno")

    def update_inventory_text(self):
        """Actualiza el texto del inventario."""
        count = len(self.inventory)
        self.inventory_text.setText(f"Inventario: {count}/{self.max_inventory}")

    # --- Movimiento hacia un objetivo específico ---
    def move_to_target(self, x, y, z=0):
        self.target_pos = Vec3(x, y, z)
        task_name = f"move_to_target_{id(self)}"
        if not self.taskMgr.hasTaskNamed(task_name):
            self.taskMgr.add(self._move_to_target_task, task_name)
    
    def remove_target(self):
        """Detiene el movimiento del agente si existe."""
        self.target_pos = None
        task_name = f"move_to_target_{id(self)}"
        if self.taskMgr.hasTaskNamed(task_name):
            self.taskMgr.remove(task_name)

    def _move_to_target_task(self, task):
        if self.health <= 0:
            return Task.cont  # Ya no puede moverse porque murio
        
        try:
            # Validar existencia del modelo
            if not hasattr(self, "model") or self.model is None:
                print("No hay modelo asociado al agente.")
                return Task.cont

            # Validar objetivo
            if not hasattr(self, "target_pos") or self.target_pos is None:
                # No hay objetivo aún, continuar sin mover
                return Task.cont

            current_pos = self.model.getPos()

            # Evitar restas con tipos inválidos
            if current_pos is None:
                print("current_pos es None, se omite el movimiento.")
                return Task.cont

            # Calcular dirección segura
            direction = self.target_pos - current_pos
            distance = direction.length()

            # Si ya llegó al objetivo
            if distance < 0.05:
                self.model.setPos(self.target_pos)
                self.target_pos = None
                print("Objetivo alcanzado.")
                return Task.done

            # Normalizar y mover
            direction.normalize()
            dt = globalClock.getDt()
            move_vector = direction * self.speed * dt

            # No pasarse del objetivo
            if move_vector.length() > distance:
                move_vector = direction * distance

            self.model.setPos(current_pos + move_vector)
            return Task.cont

        except Exception as e:
            print(f"Error en _move_to_target_task: {e}")
            # Evita que el Task se elimine por un fallo inesperado
            return Task.cont
    
    def feedHappy(self, stop_distance=0.7):
        """
        Gira al agente hacia 'happy', se desplaza, espera y arroja bolas amarillas
        con un intervalo entre cada lanzamiento, luego gira en dirección opuesta.
        """
        happy_pos = self.happy.getPos()
        agent_pos = self.model.getPos()
        
        # --- 1️- Girar hacia happy ---
        self.model.lookAt(self.happy.model)
        
        # --- 2️- Calcular posición de parada ---
        direction = happy_pos - agent_pos
        distance = direction.length()
        if distance > stop_distance:
            direction.normalize()
            target_pos = happy_pos - direction * (stop_distance - 0.1)
            if self.target_pos is None:
                self.move_to_target(target_pos.x, target_pos.y, target_pos.z)
        
        # --- 3️- Arrojar la unica bola del inventario ---
        else:
            # Aquí se añade la bola al mundo
            ball = self.drop_yellow_ball()
            self.apples.append(ball)

    def getPos(self):
        """Devuelve la posición del modelo del agente rosa."""
        return self.model.getPos()