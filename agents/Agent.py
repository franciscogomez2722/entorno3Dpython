from panda3d.core import Vec4
from direct.task import Task
from direct.gui.DirectGui import DirectWaitBar, OnscreenText
from panda3d.core import TextNode
from panda3d.core import Vec3, Vec4, CardMaker, ClockObject
from direct.task import Task
from random import choice, randint
import time
import csv
import os
globalClock = ClockObject.getGlobalClock()
from direct.interval.IntervalGlobal import Sequence, LerpScaleInterval, LerpColorScaleInterval, Func
from panda3d.core import Vec3, Vec4


class Agent:
    def __init__(self, render, loader, taskMgr, apples, grid_size=8, on_position_update=None, start_pos=(3.5, 3.5, 0.3), color=Vec4(1, 0.6, 0, 1), scale=0.3):
        """Inicializa al agente con modelo, barras e inventario."""
        self.grid_size = grid_size
        self.on_position_update = on_position_update
        self.render = render
        self.loader = loader
        self.taskMgr = taskMgr
        self.apples = apples
        #calculate energy spend
        self.numAppleRedReclectToPoint = 0
        self.energy_start_for_point = 100
        self.numAppleRedReclectToPoint = 0
        self.energy_spent = 0
        self.energy_spentTotal = 0
        self.energyPerBallBlue = 0
        self.energyPerBallYellow = 0
        self.numBallBluePerPoint = 0
        self.numPerBallYellowPerPoint = 0
        self.last_detected_urgency = -1
        self.energyPerBallBluePerPoint = 0
        self.energyPerBallYellowPerPoint = 0
        self.numBallBluePerPointF = 0
        self.numPerBallYellowPerPointF = 0

        self.urgencyLeveltoHelp = 0
        self.weakProductivity = 0
        self.last_detected_productivity = 0

        #--------------------------------
        #File to urgancy logs 
        #-------------------------------
        self.start_time = time.time()

        os.makedirs("logs", exist_ok=True)

        self.urgency_file = "logs/urgency_events.csv"

        if not os.path.exists(self.urgency_file):
            with open(self.urgency_file, "w", newline="") as f:
                writer = csv.writer(f)
                writer.writerow(["time", "source", "urgency"])

        


        # Modelo del agente
        
        self.model = self.loader.loadModel("models/smiley")
        self.model.reparentTo(self.render)
        self.model.setColor(color)
        self.model.setScale(scale)
        self.model.setPos(start_pos)
        self.model.setH(180)

        # Movimiento
        self.moving = {"up": False, "down": False, "left": False, "right": False}
        self.turning = {"left": False, "right": False}
        self.turn_speed = 25  # grados por segundo

        self.speed = 2.5  # unidades por segundo
        self.target_pos = None

        # -------------------------------
        # Vida y energía
        # -------------------------------
        self.health = 100
        self.energy = 100


        # Barra de vida (roja)
        self.health_bar = DirectWaitBar(
            text="Life",
            value=self.health,
            range=100,
            pos=(-0.9, 0, 0.9),
            scale=0.3,
            barColor=(1, 0, 0, 1)
        )
        # Texto del porcentaje de vida
        self.health_text = OnscreenText(
            text=f"{int(self.health)}%",
            pos=(-0.6, 0.88),  # ajusta según donde quieras
            scale=0.05,
            fg=Vec4(1,1,1,1),
            align=TextNode.A_left,
            mayChange=True
        )

        # Barra de energía (amarilla)
        self.energy_bar = DirectWaitBar(
            text="Energy",
            value=self.energy,
            range=100,
            pos=(-0.9, 0, 0.8),
            scale=0.3,
            barColor=(1, 1, 0, 1)
        )
        # Texto del porcentaje de energía
        self.energy_text = OnscreenText(
            text=f"{int(self.energy)}%",
            pos=(-0.6, 0.78),  # ajusta según donde quieras
            scale=0.05,
            fg=Vec4(1,1,1,1),
            align=TextNode.A_left,
            mayChange=True
        )

        #Text de numero de ball per color and cost
        self.ballBlue = OnscreenText(
            text=f"Num Ball_B:",
            pos=(0.6, 0.67),    # (x, y)
            scale=0.05,
            fg=(1, 1, 1, 1),  
            shadow=(0, 0, 0, 1)
        )
        #Text de numero de ball per color and cost
        self.ballYellow = OnscreenText(
            text=f"Num Ball_Y:",
            pos=(0.6, 0.60),    # (x, y)
            scale=0.05,
            fg=(1, 1, 1, 1),   
            shadow=(0, 0, 0, 1)
        )



        # --------------------------------
        # Inventario de bolas azules
        # --------------------------------
        self.loader = loader
        self.render = render

        self.inventory = []
        self.max_inventory = 3

        # Texto para mostrar inventario (esquina superior izquierda)
        self.inventory_text = OnscreenText(
            text="Inventario: 0/3",
            pos=(-1.3, 0.95),
            scale=0.05,
            fg=(1, 1, 1, 1),  # Azul
            align=TextNode.A_left,
            mayChange=True
        )


        self.pinkInventory = []
        self.max_pinkInventory = 1

        # Texto para mostrar inventario (esquina superior izquierda)
        self.pinkInventory_text = OnscreenText(
            text="Pink Inventario: 0/1",
            pos=(-0.8, 0.95),
            scale=0.05,
            fg=(1, 1, 1, 1),  # Azul
            align=TextNode.A_left,
            mayChange=True
        )

        # --------------------------------
        # Enerfy and life
        # --------------------------------

        self.total_energy_spent = 0
        self.total_life_spent = 0

        self.energy_spent_hud = OnscreenText(
            text="Energy Spent: 0",
            pos=(-1.3, -0.97),
            scale=0.045,
            fg=Vec4(1, 0.8, 0.3, 1),
            align=TextNode.A_left,
            mayChange=True
        )

        self.life_spent_hud = OnscreenText(
            text="Life Spent: 0",
            pos=(-1.3, -0.90),
            scale=0.045,
            fg=Vec4(1, 0.4, 0.4, 1),
            align=TextNode.A_left,
            mayChange=True
        )



        # --------------------------------
        # Tareas
        # --------------------------------
        self.taskMgr.add(self.check_collision_task, "check_collision_task")
        self.taskMgr.add(self.energy_health_task, "energy_health_task")





    # -------------------------------
    # Comportamiento del agente
    # -------------------------------

    def calculteEnergySpendForPoint(self):
        """Calcula energía gastada y reinicia contadores."""
        
        energy_now = self.energy
        self.energy_spent = self.energy_start_for_point - energy_now + (self.numAppleRedReclectToPoint * 25)
        self.energy_spentTotal = self.energy_spentTotal + self.energy_spent
        self.energyPerBallBluePerPoint = self.energyPerBallBlue
        self.energyPerBallYellowPerPoint = self.energyPerBallYellow
        self.numBallBluePerPointF = self.numBallBluePerPoint
        self.numPerBallYellowPerPointF = self.numPerBallYellowPerPoint
        
        '''
        print("===== RESUMEN DEL PUNTO =====")
        print("Energia al inicial:", self.energy_start_for_point)
        print("Energia actual:", energy_now)
        print("Manzanas rojas consumidas:", self.numAppleRedReclectToPoint)
        print("Energia recuperada:", self.numAppleRedReclectToPoint * 15)
        print("Energia gastada real:", self.energy_spent)
        print("Energia por blue ball:", self.energyPerBallBluePerPoint)
        print("Energia por yellow ", self.energyPerBallYellowPerPoint)
        print("Num blue ball:", self.numBallBluePerPoint)
        print("Num yellow ", self.numPerBallYellowPerPoint)
        print("==============================")'''

        # Reiniciar valores para el siguiente punto
        self.energy_start_for_point = energy_now
        self.numAppleRedReclectToPoint = 0
        self.energyPerBallBlue = 0
        self.energyPerBallYellow = 0
        self.numBallBluePerPoint = 0
        self.numPerBallYellowPerPoint = 0
        self.ballBlue.setText("Num Ball_B:")
        self.ballYellow.setText("Num Ball_Y:")


    def energy_health_task(self, task):
        """Si la energía está en 0, empieza a reducir vida lentamente."""
        dt = globalClock.getDt()

        # Si energía = 0, baja 2 puntos de vida por segundo
        if self.energy <= 0 and self.health > 0:
            self.update_health(-2 * dt)

        return Task.cont


    def check_collision_task(self, task):
        """Verifica si el agente se acerca a una manzana o bola azul para consumirla."""
        agent_pos = self.model.getPos()

        for apple in self.apples[:]:
            apple_pos = apple.getPos()
            distance = (agent_pos - apple_pos).length()

            # Si está cerca de una fruta

            
            if distance < 0.6:
                color = apple.getColor()

                #  Manzana roja → recupera energía
                if color.almostEqual(Vec4(1, 0, 0, 1), 0.1):
                    scale = apple.getScale().x
                    if scale > 0.05:
                        apple.setScale(scale - 0.01)
                    else:
                        apple.removeNode()
                        self.apples.remove(apple)
                        self.update_energy(+20)
                        self.numAppleRedReclectToPoint += 1

                #  Manzana verde → recupera vida
                elif color.almostEqual(Vec4(0, 1, 0, 1), 0.1):
                    scale = apple.getScale().x
                    if scale > 0.05:
                        apple.setScale(scale - 0.01)
                    else:
                        apple.removeNode()
                        self.apples.remove(apple)
                        self.update_health(+20)

                # Bola azul → la guarda en el inventario
                elif color.almostEqual(Vec4(0, 0, 1, 1), 0.1):
                    self.collect_ball(apple, self.apples, "blue")
                    

                # Bola amarilla → la guarda en el inventario
                elif color.almostEqual(Vec4(1, 1, 0, 1), 0.1):
                    self.collect_ball(apple, self.apples, "yellow")

                # Bola rosa → la guarda en el inventario rosa
                elif color.almostEqual(Vec4(1, 0, 0.5, 1), 0.1):
                    self.collect_pink_ball(apple, self.apples)
                    

        return Task.cont
    
    def collect_pink_ball(self, apple, apples_list):
        """Recolecta una bola rosa (máximo una)."""

        if len(self.pinkInventory) >= self.max_pinkInventory:
            print("Inventario rosa lleno")
            return

        self.pinkInventory.append({
            "color": Vec4(1, 0, 0.5, 1),
            "scale": apple.getScale().x
        })

        apple.removeNode()
        apples_list.remove(apple)

        self.update_pink_inventory_text()

        print("Bola rosa recogida")

    def update_pink_inventory_text(self):
        count = len(self.pinkInventory)
        self.pinkInventory_text.setText(f"Pink Inventario: {count}/1")
    
    def set_turn(self, direction, value):
        self.turning[direction] = value
    
    def set_turn_speed(self, value):
        self.turn_speed = value

    def setPos(self, x, y, z):
        self.model.setPos(x, y, z)

    def getPos(self):
        return self.model.getPos()

    def setH(self, h):
        self.model.setH(h)

    def update_health(self, amount):
        # Detectar muerte
        if self.health <= 2:
            self.model.setColor(0.2, 0.2, 0.2, 1)

        """Ajusta la vida del agente"""
        self.health = max(0, min(100, self.health + amount))
        self.health_bar["value"] = self.health
        self.health_text.setText(f"{int(self.health)}%") 

        if amount < 0:
            self.total_life_spent += abs(amount)

        self.life_spent_hud.setText(
            f"Life Spent: {round(self.total_life_spent)}"
    )

    def update_urgency(self, urgency):
        
        self.urgencyLeveltoHelp = urgency
        print("Urgency --------- "+str(self.urgencyLeveltoHelp))

        if urgency != self.last_detected_urgency:

            elapsed = time.time() - self.start_time

            with open(self.urgency_file, "a", newline="") as f:
                writer = csv.writer(f)
                writer.writerow([
                    round(elapsed,2),
                    "MAIN_AGENT",
                    urgency
                ])

            self.last_detected_urgency = urgency
    
    def update_productivity(self, productivity):
        """Actualiza la productividad que sabe el agente sobre el agente debil"""
        
        self.weakProductivity = productivity
        print("Productivity --------- "+str(self.weakProductivity))


    def drop_blue_ball(self):
        """Suelta la última bola azul del inventario frente al agente."""
        if len(self.inventory) > 0:
            ball_data = self.inventory.pop()
            self.update_inventory_text()

            # Crear bola azul y colocarla en el mundo
            ball = self.loader.loadModel("models/smiley")
            ball.reparentTo(self.render)
            ball.setColor(ball_data["color"])
            ball.setScale(ball_data["scale"])

            # Posición frente al agente
            agent_pos = self.model.getPos()
            forward = self.model.getQuat().getForward()
            drop_pos = agent_pos + forward * 1.0
            ball.setPos(drop_pos)

            print("Bola azul dropeada")
            return ball  # para que el entorno pueda agregarla a la lista global si quiere
        else:
            print("No hay bolas azules en el inventario")
            return None
        
    def drop_pink_ball(self):
        """Arroja la bola rosa con valor 9."""

        if len(self.pinkInventory) == 0:
            print("No hay bola rosa")
            return None, None

        ball_data = self.pinkInventory.pop()

        self.update_pink_inventory_text()

        ball = self.loader.loadModel("models/misc/sphere")
        ball.reparentTo(self.render)
        ball.setColor(ball_data["color"])
        ball.setScale(ball_data["scale"])

        agent_pos = self.model.getPos()
        forward = self.model.getQuat().getForward()
        drop_pos = agent_pos + forward * 1.0
        ball.setPos(drop_pos)

        print("Bola rosa arrojada")

        return ball
    
    def collect_ball(self, apple, apples_list, color_name):
        """Agrega una bola al inventario si hay espacio, según su color."""
        if len(self.inventory) < self.max_inventory:
            # Guarda color y escala de la bola
            if color_name == "blue":
                color = Vec4(0, 0, 1, 1)
                x = randint(1 , 3)
                #print("X es:::::::::::::::: "+str(x))
                self.energyPerBallBlue = self.energyPerBallBlue + x
                self.numBallBluePerPoint += 1
                self.ballBlue.setText("Num Ball_B:"+str(self.numBallBluePerPoint)+" cost: "+str(self.energyPerBallBlue))
                self.update_energy(-x)

            elif color_name == "yellow":
                color = Vec4(1, 1, 0, 1)
                y = randint(2 , 6)
                #print("Y es:::::::::::::::: "+str(y))
                self.energyPerBallYellow = self.energyPerBallYellow + y
                self.numPerBallYellowPerPoint +=1
                self.ballYellow.setText("Num Ball_Y: "+str(self.numPerBallYellowPerPoint)+" Cost: "+str(self.energyPerBallYellow))
                self.update_energy(-y)

            self.inventory.append({"color": color, "scale": apple.getScale().x})

            # Quita la bola del mundo
            apple.removeNode()
            apples_list.remove(apple)

            self.update_inventory_text()
            print(f"Bola {color_name} recogida")
        else:
            print(f"Inventario {color_name} lleno")



    def update_inventory_text(self):
        """Actualiza el texto del inventario."""
        count = len(self.inventory)
        self.inventory_text.setText(f"Inventario: {count}/{self.max_inventory}")

        # --- Movimiento por teclas ---
    def set_move(self, direction, value):
        self.moving[direction] = value

    # --- Movimiento hacia un objetivo específico ---
    def move_to_target(self, x, y, z=0):
        self.target_pos = Vec3(x, y, z)
        self.taskMgr.add(self._move_to_target_task, f"move_to_target_{id(self)}")


    def _move_to_target_task(self, task):
        if self.health <= 0:
            return Task.cont  # Ya no puede moverse porque murio XD
    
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
            self.update_energy(-5 * dt)

            # No pasarse del objetivo
            if move_vector.length() > distance:
                move_vector = direction * distance

            self.model.setPos(current_pos + move_vector)
            return Task.cont

        except Exception as e:
            print(f"Error en _move_to_target_task: {e}")
            # Evita que el Task se elimine por un fallo inesperado
            return Task.cont
    '''
    def _move_to_target_task(self, task):
        current_pos = self.model.getPos()
        direction = self.target_pos - current_pos
        distance = direction.length()

        if distance < 0.05:  # llegó al objetivo
            self.model.setPos(self.target_pos)
            self.target_pos = None
            return Task.done

        direction.normalize()
        dt = globalClock.getDt()
        move_vector = direction * self.speed * dt
        if move_vector.length() > distance:
            move_vector = direction * distance
        self.model.setPos(current_pos + move_vector)
        return Task.cont
        '''
    # --- Movimiento continuo con input ---
    def move_task(self, task):
        '''globalClock.getDt() obtiene el delta time (Δt), es decir,
            el tiempo transcurrido entre el frame anterior y el actual, medido en segundos.'''
        
        if self.health <= 0:
            return Task.cont  # Ya no puede moverse porque murio :v
        

        dt = globalClock.getDt()
        speed = self.speed * dt
        moved = False

        x, y, z = self.model.getPos()

        # Movimiento lineal
        if self.moving["up"] and y + speed < self.grid_size - 0.5:
            self.model.setH(0)
            y += speed
            moved = True
        if self.moving["down"] and y - speed > -0.5:
            self.model.setH(180)
            y -= speed
            moved = True
        if self.moving["left"] and x - speed > -0.5:
            self.model.setH(90)
            x -= speed
            moved = True
        if self.moving["right"] and x + speed < self.grid_size - 0.5:
            self.model.setH(270)
            x += speed
            moved = True

        # Rotación
        if self.turning["left"]:
            self.model.setH(self.model.getH() + self.turn_speed * dt)
        if self.turning["right"]:
            self.model.setH(self.model.getH() - self.turn_speed * dt)

        self.model.setPos(x, y, z)

        # Reducir energía si se mueve
        if moved and self.energy > 0:
            self.update_energy(-5 * dt)

        # Callback de posición
        if self.on_position_update:
            self.on_position_update(self.model.getPos())

        return Task.cont



    # --- Actualización de energía ---
    def update_energy(self, delta):
        self.energy = max(0, min(100, self.energy + delta))
        self.energy_bar["value"] = self.energy
        self.energy_text.setText(f"{int(self.energy)}%")  # actualiza texto

        # Si se gastó energía (delta negativo)
        if delta < 0:
            self.total_energy_spent += abs(delta)

        # HUD en tiempo real
        self.energy_spent_hud.setText( f"Energy Spent: {round(self.total_energy_spent)}")


    def feedHappy(self, happy, stop_distance=1.5, initial_wait=2.0, throw_interval=2.0, drop_callback=None):
        """
        Gira al agente hacia 'happy', se desplaza, espera y arroja bolas azules
        con un intervalo entre cada lanzamiento, luego gira en dirección opuesta.
        """
        happy_pos = happy.getPos()
        
        # --- 1️- Girar hacia happy ---
        self.model.lookAt(happy.model)
        
        # --- 2️- Calcular posición de parada ---
        direction = happy_pos - self.model.getPos()
        distance = direction.length()
        
        if distance > stop_distance:
            direction.normalize()
            target_pos = happy_pos - direction * stop_distance
            self.move_to_target(target_pos.x, target_pos.y, target_pos.z)

        # --- 3️- Esperar initial_wait segundos y empezar a arrojar bolas ---
        def throw_balls_task(task):
            if hasattr(task, "elapsed"):
                task.elapsed += globalClock.getDt()
            else:
                task.elapsed = 0.0
                task.next_throw = 0.0

            # Espera inicial
            if task.elapsed < initial_wait:
                return Task.cont

            # Lanzar bolas con intervalo
            if len(self.inventory) > 0:
                if task.elapsed - task.next_throw >= throw_interval:
                    if drop_callback:
                        drop_callback()  # Aquí se añade la bola al mundo
                    task.next_throw = task.elapsed          
            else:
                # Cuando se acaben las bolas, girar en dirección opuesta a happy
                #self.model.lookAt(self.model.getPos() - direction)
                return Task.done

            return Task.cont

        self.taskMgr.add(throw_balls_task, f"throw_balls_{id(self)}")

    def feedWeakAgent(self, weakAgent, stop_distance=0.8, initial_wait=2.0, drop_callback=None):
        """
        Se acerca al WeakAgent y le entrega una bola rosa.
        """

        weak_pos = weakAgent.getPos()

        # 1. Girar hacia el WeakAgent
        self.model.lookAt(weakAgent.model)

        # 2. Calcular dónde detenerse
        direction = weak_pos - self.model.getPos()
        distance = direction.length()

        if distance > stop_distance:
            direction.normalize()
            target_pos = weak_pos - direction * stop_distance
            self.move_to_target(target_pos.x, target_pos.y, target_pos.z)

        # 3. Esperar a llegar y lanzar la bola rosa
        def throw_pink_ball_task(task):

            # Esperar a que termine de caminar
            if self.target_pos is not None:
                return Task.cont

            if not hasattr(task, "elapsed"):
                task.elapsed = 0.0
            else:
                task.elapsed += globalClock.getDt()

            # Espera antes de lanzar
            if task.elapsed < initial_wait:
                return Task.cont

            # Si no tiene bola rosa termina
            if len(self.pinkInventory) == 0:
                return Task.done

            # Arrojar la bola rosa
            if drop_callback:
                drop_callback()

            return Task.done

        self.taskMgr.add(
            throw_pink_ball_task,
            f"feed_weak_agent_{id(self)}"
        )