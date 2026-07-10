from panda3d.core import Vec4

class Apple:
    def __init__(self, loader, render, color: Vec4, categoria="default"):
        """Representa una manzana en el entorno con propiedades."""
        self.color = color
        self.categoria = categoria

        #Cetegorias
        # fruta comestible = "1"

        if categoria == "default" or categoria == "1":
            self.comestible = True
            self.funcionalidad = "alimento"
            self.forma = "esfera"
            # Crear el modelo 3D
            self.model = loader.loadModel("models/misc/sphere")
            self.model.reparentTo(render)
            self.model.setColor(color)
            self.model.setScale(0.2)

        elif categoria == "2":
            self.comestible = True
            self.funcionalidad = "Veneno"
            self.forma = "botella"
            
            # Cargar el modelo GLB
            self.model = render.attachNewNode("poison_witch")
            model_inner = loader.loadModel("models/poison_witch.glb")
            model_inner.reparentTo(self.model)
            self.model.setScale(.5)

    def getFuncionalidad(self):
        """Devuelve el color actual del modelo 3D."""
        return self.funcionalidad

    def set_position(self, x, y, z=0.5):
        """Posiciona la manzana en el entorno."""
        self.model.setPos(x, y, z)

    def getPos(self):
        """Devuelve la posición del modelo 3D."""
        return self.model.getPos()
    
    def getColor(self):
        """Devuelve el color actual del modelo 3D."""
        return self.model.getColor()
    
    def getScale(self):
        """Devuelve la escala actual del modelo 3D."""
        return self.model.getScale()

    def setScale(self, value):
        self.model.setScale(value)

    def removeNode(self):
        self.model.removeNode()

    def getX(self):
        return self.model.getX()
    
    def getY(self):
        return self.model.getY()
    
    def __repr__(self):

     return f"Apple(color={self.color}, categoria={self.categoria}, pos={self.getPos()})"

