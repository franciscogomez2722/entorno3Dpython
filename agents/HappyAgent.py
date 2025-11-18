from panda3d.core import Vec4
from direct.gui.DirectGui import DirectWaitBar
from direct.task import Task
import numpy as np

class HappyAgent:
    """Agente rosa que se alegra al consumir esferas azules."""

    def __init__(self, render, loader, taskMgr, apples, start_pos=(1, 1, 0.3), speed=1.5):
        """Inicializa el agente feliz."""
        self.render = render
        self.loader = loader
        self.taskMgr = taskMgr
        self.apples = apples
        self.speed = speed

        # -------------------------------
        # Modelo del agente
        # -------------------------------
        '''
        self.model = self.loader.loadModel("models/smiley")
        self.model.reparentTo(self.render)
        self.model.setColor(Vec4(1, 0, 1, 1))  # Rosa'''
        self.model = render.attachNewNode("cow_havest_moon")
        model_inner = loader.loadModel("models/cow_havest_moon.glb")
        model_inner.reparentTo(self.model)
        model_inner.setPos(0, 0, 1)
        self.model.setScale(.5)

        self.model.setScale(0.3)
        self.model.setPos(start_pos)

        # -------------------------------
        # Estado interno
        # -------------------------------
        self.joy = 0

        # Barra de alegría
        self.joy_bar = DirectWaitBar(
            text="Satisfaction",
            value=self.joy,
            range=100,
            pos=(0.8, 0, 0.84),
            scale=0.3,
            barColor=(1, 0, 1, 1)
        )

        # -------------------------------
        # Tareas
        # -------------------------------
        self.taskMgr.add(self.happy_behavior_task, "happy_behavior_task")

    # -------------------------------
    # Comportamiento principal
    # -------------------------------
    def happy_behavior_task(self, task):
        """El agente rosa busca y consume esferas azules cercanas."""
        agent_pos = self.model.getPos()

        for apple in self.apples[:]:
            color = apple.getColor()

            # Detecta bolas azules
            if color.almostEqual(Vec4(0, 0, 1, 1), 0.1):
                distance = (apple.getPos() - agent_pos).length()

                # Si está cerca, consumirla
                if distance < 0.6:
                    self.taskMgr.add(self._consume_animation(apple), f"consume_{id(apple)}")
                    self.apples.remove(apple)
                    self.joy = min(100, self.joy + 10)
                    self.joy_bar["value"] = self.joy

        return Task.cont

    # -------------------------------
    # Animación de consumo
    # -------------------------------
    def _consume_animation(self, apple):
        """Animación de reducción al consumir una esfera azul."""
        def task(t):
            scale = apple.getScale().x
            scale -= 0.0008
            if scale <= 0:
                apple.removeNode()
                return Task.done
            apple.setScale(scale)
            return Task.cont
        return task

    # -------------------------------
    # Métodos auxiliares para posición
    # -------------------------------
    def getPos(self):
        """Devuelve la posición del modelo del agente rosa."""
        return self.model.getPos()


