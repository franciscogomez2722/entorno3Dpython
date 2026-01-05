from panda3d.core import Vec4
from direct.task import Task
import numpy as np

from panda3d.core import Vec3, Vec4, CardMaker, ClockObject
globalClock = ClockObject.getGlobalClock()

class Enemy:
    def __init__(self, render, loader, taskMgr, agent, enemy_speed=1.0):
        """Inicializa al enemigo, su modelo y comportamiento."""
        self.render = render
        self.loader = loader
        self.taskMgr = taskMgr
        self.agent = agent
        self.enemy_speed = enemy_speed

        # -------------------------------
        # Modelo principal del enemigo
        # -------------------------------
        '''
        self.model = self.loader.loadModel("models/smiley")
        self.model.reparentTo(self.render)
        self.model.setColor(Vec4(0, 0, 0, 1))  # negro
        self.model.setScale(0.3)
        self.model.setPos(5, 5, 0.3)'''
        # Cargar el modelo GLB
        self.model = render.attachNewNode("space_maintenance_robot")
        model_inner = loader.loadModel("models/space_maintenance_robot.glb")
        model_inner.reparentTo(self.model)
        model_inner.setH(180)
        self.model.setScale(.3)
        self.model.setPos(5, 5, 0.3)

        

        # -------------------------------
        # Rango visual del enemigo
        # -------------------------------
        self.range_visual = self.loader.loadModel("models/smiley")
        self.range_visual.reparentTo(self.model)
        self.range_visual.setScale(6)  # radio de detección
        self.range_visual.setColor(0, 0, 0, 0.2)
        self.range_visual.setTransparency(True)

        # -------------------------------
        # Tarea de comportamiento
        # -------------------------------
        self.taskMgr.add(self.enemy_behavior_task, "enemy_behavior_task")

    # -------------------------------
    # Comportamiento del enemigo
    # -------------------------------
    def enemy_behavior_task(self, task):
        """Controla el comportamiento del enemigo: persigue al agente y le quita vida."""
        dt = globalClock.getDt()
        enemy_pos = self.model.getPos()
        agent_pos = self.agent.model.getPos()

        # Calcular dirección hacia el agente
        direction = agent_pos - enemy_pos
        distance = direction.length()

        # Si está cerca, el enemigo se mueve hacia el agente
        if distance < 2.0 and distance > 0.1:
            direction.normalize()
            enemy_pos += direction * self.enemy_speed * dt
            self.model.setPos(enemy_pos)

            # Apuntar hacia el agente
            angle = np.degrees(np.arctan2(direction.getX(), direction.getY()))
            self.model.setH(angle)

        # Si está muy cerca, baja la vida del jugador
        if distance <= 0.4:
            self.agent.update_health(-2.5 * dt)

        return Task.cont
    
    def getPos(self):
        return self.model.getPos()

