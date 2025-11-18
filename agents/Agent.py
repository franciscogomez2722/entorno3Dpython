from panda3d.core import Vec4
from direct.task import Task
from direct.gui.DirectGui import DirectWaitBar, OnscreenText
from panda3d.core import TextNode
from panda3d.core import Vec3, Vec4, CardMaker, ClockObject
from direct.task import Task
globalClock = ClockObject.getGlobalClock()


class Agent:
    def __init__(self, render, loader, taskMgr, apples, grid_size=8, on_position_update=None, start_pos=(3.5, 3.5, 0.3), color=Vec4(1, 0.6, 0, 1), scale=0.3):
        """Inicializa al agente con modelo, barras e inventario."""
        self.grid_size = grid_size
        self.on_position_update = on_position_update
        self.render = render
        self.loader = loader
        self.taskMgr = taskMgr
        self.apples = apples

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
        self.turn_speed = 30  # grados por segundo

        self.speed = 2.5  # unidades por segundo
        self.target_pos = None

        # -------------------------------
        # Vida y energía
        # -------------------------------
        self.health = 100
        self.energy = 100

        # Barra de vida (roja)
        self.health_bar = DirectWaitBar(
            text="Vida",
            value=self.health,
            range=100,
            pos=(-0.8, 0, 0.9),
            scale=0.3,
            barColor=(1, 0, 0, 1)
        )

        # Barra de energía (amarilla)
        self.energy_bar = DirectWaitBar(
            text="Energía",
            value=self.energy,
            range=100,
            pos=(-0.8, 0, 0.8),
            scale=0.3,
            barColor=(1, 1, 0, 1)
        )


        # --------------------------------
        # Inventario de bolas azules
        # --------------------------------
        self.loader = loader
        self.render = render

        self.blue_inventory = []
        self.max_inventory = 3

        # Texto para mostrar inventario (esquina superior izquierda)
        self.inventory_text = OnscreenText(
            text="Inventario azul: 0/3",
            pos=(-1.2, 0.95),
            scale=0.05,
            fg=(0, 0, 1, 1),  # Azul
            align=TextNode.A_left,
            mayChange=True
        )


        # --------------------------------
        # Tareas
        # --------------------------------
        self.taskMgr.add(self.check_collision_task, "check_collision_task")




    # -------------------------------
    # Métodos auxiliares
    # -------------------------------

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
                        self.update_energy(+15)


                #  Manzana verde → recupera vida
                elif color.almostEqual(Vec4(0, 1, 0, 1), 0.1):
                    scale = apple.getScale().x
                    if scale > 0.05:
                        apple.setScale(scale - 0.01)
                    else:
                        apple.removeNode()
                        self.apples.remove(apple)
                        self.update_health(+10)

                # Bola azul → la guarda en el inventario
                elif color.almostEqual(Vec4(0, 0, 1, 1), 0.1):
                    self.collect_blue_ball(apple, self.apples)

        return Task.cont
    
    def set_turn(self, direction, value):
        self.turning[direction] = value

    def setPos(self, x, y, z):
        self.model.setPos(x, y, z)

    def getPos(self):
        return self.model.getPos()

    def setH(self, h):
        self.model.setH(h)

    def update_health(self, amount):
        """Ajusta la vida del agente"""
        self.health = max(0, min(100, self.health + amount))
        self.health_bar["value"] = self.health
    
    def drop_blue_ball(self):
        """Suelta la última bola azul del inventario frente al agente."""
        if len(self.blue_inventory) > 0:
            ball_data = self.blue_inventory.pop()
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
    
    def collect_blue_ball(self, apple, apples_list):
        """Agrega una bola azul al inventario si hay espacio."""
        if len(self.blue_inventory) < self.max_inventory:
            # Guarda color y escala de la bola
            self.blue_inventory.append({"color": Vec4(0, 0, 1, 1), "scale": apple.getScale().x})

            # Quita la bola del mundo
            apple.removeNode()
            apples_list.remove(apple)

            self.update_inventory_text()
            print("Bola azul recogida")
        else:
            print("Inventario azul lleno")


    def update_inventory_text(self):
        """Actualiza el texto del inventario."""
        count = len(self.blue_inventory)
        self.inventory_text.setText(f"Inventario azul: {count}/{self.max_inventory}")

        # --- Movimiento por teclas ---
    def set_move(self, direction, value):
        self.moving[direction] = value

    # --- Movimiento hacia un objetivo específico ---
    def move_to_target(self, x, y, z=0):
        self.target_pos = Vec3(x, y, z)
        self.taskMgr.add(self._move_to_target_task, f"move_to_target_{id(self)}")


    def _move_to_target_task(self, task):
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
            if len(self.blue_inventory) > 0:
                if task.elapsed - task.next_throw >= throw_interval:
                    if drop_callback:
                        drop_callback()  # Aquí se añade la bola al mundo
                    task.next_throw = task.elapsed
            else:
                # Cuando se acaben las bolas, girar en dirección opuesta a happy
                self.model.lookAt(self.model.getPos() - direction)
                return Task.done

            return Task.cont

        self.taskMgr.add(throw_balls_task, f"throw_balls_{id(self)}")


