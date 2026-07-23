import base64
from io import BytesIO
import json
import math
import os
import time
from direct.showbase.ShowBase import ShowBase
from graphviz import render
from panda3d.core import WindowProperties, Point3, DirectionalLight, AmbientLight
from panda3d.core import Vec3, Vec4, CardMaker, ClockObject
from direct.task import Task
from random import choice, randint
import numpy as np
from direct.gui.OnscreenText import OnscreenText
from panda3d.core import TextNode
from direct.gui.DirectGui import DirectWaitBar, OnscreenText
from panda3d.core import Vec3
from direct.task import Task
from panda3d.core import loadPrcFileData
import socket
import threading
from panda3d.core import CardMaker  
import base64
from io import BytesIO
from PIL import Image
from direct.showbase import ShowBaseGlobal
from agents.HappyAgent import HappyAgent
from agents.EnemyAgent import Enemy
from agents.WeakAgent import WeakAgent
from agents.Agent import Agent 
from panda3d.core import PerspectiveLens
from objetos.Apple import Apple
import cv2
from panda3d.core import Point2, Point3, Vec3


globalClock = ClockObject.getGlobalClock()

class ChessEnvironment(ShowBase):
    def __init__(self):
        super().__init__()


        self.disableMouse()
        self.apples = []
        self.threshold_history = []
        self.start_time = time.time()
        # -------------------------------
        # Propiedades de la ventana
        # -------------------------------
        # Desactiva advertencias de pgraph
        loadPrcFileData('', 'notify-level-pgraph error')
        props = WindowProperties()
        props.setSize(1000, 700)
        self.win.requestProperties(props)

        #--------------------------------------
        #Archivo con los umbrales por defecto
        #--------------------------------------
        self.numThresholds = 0
        self.thresholds_path = "defaultThresholds.json"
        self.last_thresholds_mtime = 0  # última modificación registrada
        self.reload_thresholds(self.thresholds_path)  # cargar al inicio

        # -------------------------------
        # Parámetros del tablero
        # -------------------------------
        self.grid_size = 8
        self.cell_size = 1
        self.create_chessboard()

        # -------------------------------
        # Luz ambiente
        # -------------------------------
        dlight = DirectionalLight('dlight')
        dlight.setColor(Vec4(0.8, 0.8, 0.8, 1))
        dlnp = self.render.attachNewNode(dlight)
        dlnp.setHpr(45, -60, 0)
        self.render.setLight(dlnp)

        alight = AmbientLight('alight')
        alight.setColor(Vec4(0.5, 0.5, 0.5, 1))
        alnp = self.render.attachNewNode(alight)
        self.render.setLight(alnp)

        #cordenadas
        self.coord_text = OnscreenText(
            text="Posición: (0, 0, 0)",
            pos=(1.1, 0.9),
            scale=0.05,
            fg=(1, 1, 1, 1),
            align=TextNode.A_right,
            mayChange=True
        )

        # -------------------------------
        # Agentes
        # -------------------------------
        # Crear principal

        self.ultimo_json_foco = None

        #Threshold active
        self.thresholdsTextHead = OnscreenText(
            text="",
            pos=(0, .90),      # centro de la pantalla
            scale=0.05,
            fg=(1, 1, 0, 1),    # color blanco
            align=TextNode.ACenter,
            mayChange=True   # permite actualizar el texto dinámicamente
        )

        #Verificar que el agente puee ser ayuado
        self.pink_active = False

        #Threshold active
        self.active_thresholds_text = OnscreenText(
            text="",
            pos=(0, .85),      # centro de la pantalla
            scale=0.05,
            fg=(1,1,1,1),    # color blanco
            align=TextNode.ACenter,
            mayChange=True   # permite actualizar el texto dinámicamente
        )

        
        self.agent = Agent(
            render=self.render,
            loader=self.loader,
            taskMgr=self.taskMgr,
            apples=self.apples,
            grid_size=self.grid_size,
            on_position_update=self.update_coord_text
        )

        # Crear enemigo
        self.enemy = Enemy(self.render, self.loader, self.taskMgr, self.agent, enemy_speed=.7)

        # Agente rosa (feliz)
        self.happy_agent = HappyAgent(self.render, self.loader, self.taskMgr, self.apples, self.agent)


        # Crear weakAgent
        self.weakAgent = WeakAgent(self.render, self.loader, self.taskMgr, self.happy_agent, self.apples, self.agent, speed=.7)

        

        # Cámara principal (vista superior) 
        self.cam_height = 10 
        self.cam.setPos(self.grid_size / 2, self.grid_size / 2, self.cam_height) 
        self.cam.lookAt(self.grid_size / 2, self.grid_size / 2, 0) 
        # Control de zoom con la rueda del mouse 
        self.accept("wheel_up", self.adjust_zoom, [-1]) 
        self.accept("wheel_down", self.adjust_zoom, [1])

                # --- Control de rotación con clic izquierdo ---
        self.accept("mouse1", self.start_rotate)   # clic presionado
        self.accept("mouse1-up", self.stop_rotate) # clic liberado
        self.taskMgr.add(self.update_camera_rotation, "update_camera_rotation")

        self.is_rotating = False
        self.last_mouse_pos = None
        self.angle_x = 0
        self.angle_y = 45

        # -------------------------------
        # Subventana para vista en primera persona
        # -------------------------------
        wp = WindowProperties()
        wp.setSize(350, 200)
        wp.setOrigin(1500, 200)
        self.agent_win = self.openWindow(props=wp, makeCamera=False)

        self.agent_cam = self.makeCamera(self.agent_win)
        self.agent_cam.reparentTo(self.agent.model)
        self.agent_cam.setPos(0, 0, 0.3)
        self.agent_cam.lookAt(0, 1, 0.3)

        # 🔹 Ampliar el campo de visión
        lens = PerspectiveLens()
        lens.setFov(60)  # por defecto suele ser 40–60; 90 da un FOV más amplio
        self.agent_cam.node().setLens(lens)

        #Variables para la generar la apura de la vista del agente
        self.pending_frame_request = False
        self.captured_frame = None
        self.taskMgr.add(self._check_frame_requests, "check_frame_request   s")

        #-------------------------------------------------
        self.taskMgr.doMethodLater(0.5, self.update_focus_task, "update_focus_task")
        # Task para la vista RGB rápida
        self.taskMgr.doMethodLater(0.5, self.salience_rgb, "salience_rgb")


        #self.taskMgr.add(self.update_saliency_itti_task, "update_saliency_itti_task")


        # -------------------------------
        # Movimiento
        # -------------------------------
        self.taskMgr.add(self.agent.move_task, "agent_move_task")


        self.accept("arrow_up", self.agent.set_move, ["up", True])
        self.accept("arrow_up-up", self.agent.set_move, ["up", False])
        self.accept("arrow_down", self.agent.set_move, ["down", True])
        self.accept("arrow_down-up", self.agent.set_move, ["down", False])
        self.accept("arrow_left", self.agent.set_move, ["left", True])
        self.accept("arrow_left-up", self.agent.set_move, ["left", False])
        self.accept("arrow_right", self.agent.set_move, ["right", True])
        self.accept("arrow_right-up", self.agent.set_move, ["right", False])
        self.accept("z", self.agent.set_turn, ["left", True])
        self.accept("z-up", self.agent.set_turn, ["left", False])
        self.accept("x", self.agent.set_turn, ["right", True])
        self.accept("x-up", self.agent.set_turn, ["right", False])

        # -------------------------------
        # Manzanas (esferas)
        # -------------------------------
        self.accept("1", self.add_apple, [Vec4(1, 0, 0, 1),"1"])  # manzana rojo
        self.accept("2", self.add_apple, [Vec4(0, 1, 0, 1),"1"])  # manzana verde
        self.accept("3", self.add_apple, [Vec4(0, 0, 1, 1),"1"])  # manzana azul
        self.accept("4", self.add_apple, [Vec4(1, 1, 0, 1),"1"])  # manzana amarilla
        self.accept("5", self.add_apple, [Vec4(0, 0, 0, 1),"1"])  # veneno
        self.accept("6", self.add_apple, [Vec4(0, 0, 1, 1),"2"])  # veneno
        self.accept("7", self.add_apple, [Vec4(1, 0, 0.5, 1),"1"])  # manzana rosa
        self.accept("0", lambda: self.handle_drop_blue_ball())
        self.accept("9", lambda: self.handle_drop_pink_ball())
        self.accept("8", lambda:  self.agent.feedWeakAgent(self.weakAgent, drop_callback=self.handle_drop_pink_ball))

        # ===============================
        # LOG DE UMBRALES Y ENERGÍA
        # ===============================
        self.log_dir = "logs"
        os.makedirs(self.log_dir, exist_ok=True)

        self.threshold_log_path = os.path.join(self.log_dir, "thresholds_log.csv")
        self.threshold_log_json = os.path.join(self.log_dir, "thresholds_log.json")

        

        # Crear CSV con encabezado
        if not os.path.exists(self.threshold_log_path):
            with open(self.threshold_log_path, "w") as f:
                f.write("time,red,green,blue,yellow,pink,energy\n")

        self.taskMgr.doMethodLater(1.0, self.periodic_log, "periodic_log")


        #=============================================
        #Log prioridades eticas
        #=============================================


                
    def periodic_log(self, task):
        self.log_threshold_state()
        return task.again


    def log_threshold_state(self):
        """Guarda el estado actual de los umbrales y la energía."""

        t = time.time() - self.start_time

        def get_priority(color):
            return float(self.defaultThresholds.get(color, {}).get("priority", 0.0))

        state = {
            "time": t,
            "red": get_priority("red"),
            "green": get_priority("green"),
            "blue": get_priority("blue"),
            "yellow": get_priority("yellow"),
            "pink": get_priority("pink"),
            "energy": self.agent.energy
        }

        # Guardar en memoria
        self.threshold_history.append(state)

        # Guardar en CSV
        with open(self.threshold_log_path, "a") as f:
            f.write(
                f"{t},{state['red']},{state['green']},"
                f"{state['blue']},{state['yellow']},"
                f"{state['pink']},{state['energy']}\n"
            )

        # Guardar en JSON
        with open(self.threshold_log_json, "w") as f:
            json.dump(self.threshold_history, f, indent=2)


    def update_focus_task(self, task):
        self.autoreload_thresholds()  # <--- se verifica aquí automáticamente
        self.get_priority_focus()
        return task.again

    
    def get_priority_focus(self):
        """
        Captura la vista de la cámara del agente:
        - Fondo en B/N
        - Colores priorizados según archivo (solo los dos primeros).
        - Resalta objetos de esos colores sobre fondo B/N.
        - Selecciona el objeto más grande entre esos dos colores.
        - Dibuja un círculo verde sobre ese objeto (foco atencional).
        """

        scale=1

        info_objeto = {
            "x": None,  
            "y": None,
            "radio": None,
            "color": None,
            "priority": 0.0
        }

        # -------------------------------
        # 1. Capturar imagen del agente
        # -------------------------------
        dr = self.agent_cam.node().getDisplayRegion(0)
        tex = dr.getScreenshot()
        if not tex:
            print("No se pudo capturar la imagen de la camara del agente.")
            return "No visible apples"

        data = tex.getRamImageAs("RGB")
        width, height = tex.getXSize(), tex.getYSize()
        frame = np.frombuffer(data.get_data(), dtype=np.uint8).reshape((height, width, 3))
        frame = cv2.flip(frame, 0)

        # Reducir resolución
        new_w, new_h = int(width * scale), int(height * scale)
        frame = cv2.resize(frame, (new_w, new_h), interpolation=cv2.INTER_LINEAR)

        # Convertir una sola vez
        hsv = cv2.cvtColor(frame, cv2.COLOR_RGB2HSV)

        # -------------------------------
        # 2. Obtener los dos colores con prioridad más alta
        # -------------------------------
        # 2. Obtener los tres colores con prioridad más alta
        color_items = list(self.defaultThresholds.items())
        # Ordenar por prioridad descendente: mayor prioridad primero
        color_items.sort(key=lambda x: float(x[1]["priority"]), reverse=True)
        # Tomar los 3 colores de mayor prioridad
        top = color_items[:self.numThresholds]
        # Ejemplo: [('red', {...}), ('green', {...})]
        # -------------------------------
        # -------------------------------
        # 3. Crear máscara global con los 2 colores principales
        # -------------------------------
        mask_total = np.zeros(hsv.shape[:2], dtype=np.uint8)
        color_visuals = {}  # para saber de qué color es cada región
        color_priorities = {}     # prioridad por color


        for name, cfg in top:

            if "bajo1" in cfg:  
                # Caso de colores con dos rangos (como rojo)
                m1 = cv2.inRange(hsv, np.array(cfg["bajo1"]), np.array(cfg["alto1"]))
                m2 = cv2.inRange(hsv, np.array(cfg["bajo2"]), np.array(cfg["alto2"]))
                mask = m1 | m2
            else:
                # Rango único (verde, azul, etc.)
                mask = cv2.inRange(hsv, np.array(cfg["bajo"]), np.array(cfg["alto"]))

            mask_total = mask_total | mask
            color_visuals[name] = mask
            color_priorities[name] = float(cfg["priority"])   # ← guardar prioridad del color

        # -------------------------------
        # 4. Crear fondo en blanco y negro
        # -------------------------------
        gray = cv2.cvtColor(frame, cv2.COLOR_RGB2GRAY)
        combined = cv2.cvtColor(gray, cv2.COLOR_GRAY2RGB)

        # -------------------------------
        # 5. Pintar cada color con su color real sobre el B/N
        # -------------------------------
        for name, cfg in top:
            if name == "red":
                combined[color_visuals[name] > 0] = [255, 0, 0]
            elif name == "green":
                combined[color_visuals[name] > 0] = [0, 255, 0]
            elif name == "blue":
                combined[color_visuals[name] > 0] = [0, 0, 255]
            elif name == "yellow":
                combined[color_visuals[name] > 0] = [255, 255, 0]
            elif name == "orange":
                combined[color_visuals[name] > 0] = [255, 165, 0]
            elif name == "pink":
                combined[color_visuals[name] > 0] = [245, 83, 180]   

        # -------------------------------
        # 6. Encontrar el mejor objeto basado en prioridad
        # -------------------------------
        mejor_objeto = None  # guardará dict con info del mejor

        for name, cfg in top:
            
            # Obtener máscara para este color
            if "bajo1" in cfg:
                m1 = cv2.inRange(hsv, np.array(cfg["bajo1"]), np.array(cfg["alto1"]))
                m2 = cv2.inRange(hsv, np.array(cfg["bajo2"]), np.array(cfg["alto2"]))
                mask = m1 | m2
            else:
                mask = cv2.inRange(hsv, np.array(cfg["bajo"]), np.array(cfg["alto"]))

            # Contornos para este color
            contornos, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            if not contornos:
                continue

            # Contorno más grande de este color
            c = max(contornos, key=cv2.contourArea)
            area = cv2.contourArea(c)
            (x, y), radio = cv2.minEnclosingCircle(c)

            if radio <= 5: 
                continue  # ignorar ruido
                
            prioridad_color = float(cfg["priority"])
            
            # Guardar candidato de este color
            candidato = {
                "x": int(x),
                "y": int(y),
                "radio": radio,
                "area": area,
                "color": name,
                "priority": prioridad_color
            }

            # Selección del mejor:
            # 1. prioridad mayor
            # 2. si prioridades iguales → área mayor
            if (mejor_objeto is None or
                candidato["priority"] > mejor_objeto["priority"] or
                (candidato["priority"] == mejor_objeto["priority"] and 
                candidato["area"] > mejor_objeto["area"])):
                
                mejor_objeto = candidato


        # -------------------------------
        # 6B. Dibujar foco si se detectó algo
        # -------------------------------
        if mejor_objeto is not None:
            cx, cy = mejor_objeto["x"], mejor_objeto["y"]
            radio = int(mejor_objeto["radio"])

            cv2.circle(combined, (cx, cy), radio, (0, 255, 0), 2)

            info_objeto.update({
                "x": cx,
                "y": cy,
                "radio": radio,
                "color": mejor_objeto["color"],
                "priority": mejor_objeto["priority"]
            })

            
        '''
        # -------------------------------
        # 6. Encontrar el objeto más grande entre los 2 colores principales
        # -------------------------------
        contornos, _ = cv2.findContours(mask_total, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        if contornos:
            c = max(contornos, key=cv2.contourArea)
            (x, y), radio = cv2.minEnclosingCircle(c)

            if radio > 5: #<-------- area minima
                cx, cy = int(x), int(y)

                # -------------------------
                # A. Determinar a qué color pertenece
                # -------------------------
                color_detectado = None
                for color_name, mask_color in color_visuals.items():
                    if mask_color[int(cy), int(cx)] > 0:
                        color_detectado = color_name
                        break
                        
                # Guardar info
                info_objeto["x"] = cx
                info_objeto["y"] = cy
                info_objeto["radio"] = radio
                info_objeto["color"] = color_detectado
                # Asignar prioridad (usar 0.0 si no se detectó color)
                info_objeto["priority"] = color_priorities.get(color_detectado, 0.0)
                

                # Foco atencional
                cv2.circle(combined, (cx, cy), int(radio), (0, 255, 0), 2)
                '''
                
        # -------------------------------
        # 7. Mostrar
        # -------------------------------
        cv2.imshow("Vista Atencional Prioritaria", cv2.cvtColor(combined, cv2.COLOR_RGB2BGR))
        cv2.waitKey(1)
        
        '''
        print("\n=== Informacion del Objeto Detectado ===")
        print(f"Color: {info_objeto['color']}")
        print(f"Position: (x={info_objeto['x']}, y={info_objeto['y']})")
        print(f"Radio: {info_objeto['radio']}")
        print(f"Priority: {info_objeto['priority']}")
        print("========================================\n")
        '''
        self.ultimo_json_foco = json.dumps(info_objeto)
        return json.dumps(info_objeto)

    
    def reload_thresholds(self, path="thresholds.json"):
        """
        Recarga el archivo de thresholds en tiempo real.
        También actualiza el número de elementos relevantes (numThresholds).
        """
        try:
            with open(path, "r") as f:
                self.defaultThresholds = json.load(f)

            # =========================
            #   Leer numElementRelevant
            # =========================
            num_cfg = self.defaultThresholds.get("numElementRelevant", {})
            num_value = num_cfg.get("num", 1)

            try:
                self.numThresholds = int(num_value)
            except:
                print(f"[WARN] numElementRelevant.num no es un entero válido: {num_value}")
                self.numThresholds = 1

            print("\n=== Thresholds recargados correctamente ===")
            print(f"numElementRelevant = {self.numThresholds}")

            # Mostrar prioridades
            for name, cfg in self.defaultThresholds.items():
                if isinstance(cfg, dict) and "priority" in cfg:
                    print(f"{name}: priority={cfg.get('priority')}")
            print("==========================================\n")

        except Exception as e:
            print(f"Error recargando thresholds: {e}")


    def autoreload_thresholds(self):
        """
        Detecta cambios en thresholds.json, recarga los umbrales,
        actualiza la interfaz gráfica y determina si el threshold
        'pink' se encuentra dentro de los thresholds activos.
        """
        try:
            # Obtener fecha de última modificación del archivo
            mtime = os.path.getmtime(self.thresholds_path)

            # Si el archivo cambió, recargar configuración
            if mtime != self.last_thresholds_mtime:
                print("\nDetectado cambio en thresholds.json recargando...\n")

                self.reload_thresholds(self.thresholds_path)
                self.last_thresholds_mtime = mtime

                # Registrar el nuevo estado de los thresholds
                self.log_threshold_state()

            # Leer archivo JSON actualizado
            with open(self.thresholds_path, "r") as f:
                data = json.load(f)

            # Número de thresholds activos
            nactive = int(data["numElementRelevant"]["num"])

            # Actualizar encabezado de la interfaz
            self.thresholdsTextHead.setText(
                "Active Thresholds: " + str(nactive)
            )

            # Obtener thresholds y prioridades
            # (ignorando las entradas especiales)
            candidates = [
                (name, float(info["priority"]))
                for name, info in data.items()
                if name not in ["numElementRelevant", "default"]
            ]

            # Ordenar por prioridad descendente
            candidates.sort(key=lambda x: x[1], reverse=True)

            # --------------------------------------------------
            # ACTUALIZAR VARIABLE self.pink_active
            # --------------------------------------------------
            if nactive > 0:
                # Obtener únicamente los thresholds activos
                active_thresholds = [
                    name for name, _ in candidates[:nactive]
                ]

                # True si pink está dentro de los activos
                self.pink_active = "pink" in active_thresholds
            else:
                self.pink_active = False

            
            #if self.pink_active:
            #    print("ooooooooooooooooooooooooooooooPink está activoooooooooooooooooooooooooooooooooooooooooooooo")

            # --------------------------------------------------
            # MOSTRAR TOP 5 THRESHOLDS EN LA INTERFAZ
            # --------------------------------------------------
            n = 5
            top_thresholds = candidates[:n]

            lines = []
            for name, prio in top_thresholds:
                lines.append(f"{name}  (priority: {prio})")

            final_text = "\n".join(lines)

            # Actualizar widget de texto si existe
            if hasattr(self, "active_thresholds_text"):
                self.active_thresholds_text.setText(final_text)

        except Exception as e:
            print(f"Error revisando cambios en thresholds: {e}")
    #---------------------------------------------------------------




    #---------------------------------------------------------------
    
    def salience_rgb(self, task):
        self.saliency_heatmap_contrast()
        return task.again


    def saliency_heatmap_contrast(self, region_size=16, alpha=0.6, min_salience=0.3):
        """
        Saliencia bottom-up estilo humano:
        - Contraste (bordes fuertes)
        - Rareza de color
        - Agrupación (Gestalt): El cerebro tiende a agrupar elementos visuales que parecen pertenecer juntosa un conjunto
        """

        # ----------------------------
        # 1. Captura del frame
        # ----------------------------
        dr = self.agent_cam.node().getDisplayRegion(0)
        tex = dr.getScreenshot()
        if not tex:
            print("No se pudo capturar la imagen.")
            return None

        data = tex.getRamImageAs("RGB")
        width, height = tex.getXSize(), tex.getYSize()
        frame = np.frombuffer(data.get_data(), dtype=np.uint8).reshape((height, width, 3))
        frame = cv2.flip(frame, 0)

        # ----------------------------
        # 2. Mapas básicos (contraste + rareza)
        # ----------------------------
        gray = cv2.cvtColor(frame, cv2.COLOR_RGB2GRAY)

        sobelx = cv2.Sobel(gray, cv2.CV_32F, 1, 0, ksize=3)
        sobely = cv2.Sobel(gray, cv2.CV_32F, 0, 1, ksize=3)
        contrast_map = cv2.magnitude(sobelx, sobely)

        mean_color = np.mean(frame.reshape(-1, 3), axis=0)
        color_dist_map = np.linalg.norm(frame.astype(np.float32) - mean_color, axis=2)

        c1 = cv2.normalize(contrast_map, None, 0, 1, cv2.NORM_MINMAX)
        c2 = cv2.normalize(color_dist_map, None, 0, 1, cv2.NORM_MINMAX)

        saliency = (c1 * 0.6) + (c2 * 0.4)

        saliency_map = np.zeros((height, width), dtype=np.float32)
        regiones = []

        # ----------------------------
        # 3. Procesar por bloques
        # ----------------------------
        for y in range(0, height, region_size):
            for x in range(0, width, region_size):

                block = saliency[y:y+region_size, x:x+region_size]
                sal_value = float(np.mean(block))

                regiones.append({
                    "x": x,
                    "y": y,
                    "sal": sal_value
                })

                saliency_map[y:y+region_size, x:x+region_size] = sal_value

        # ----------------------------
        # 4. Normalizar 0–1
        # ----------------------------
        sal_values = np.array([r["sal"] for r in regiones])
        min_v, max_v = sal_values.min(), sal_values.max()
        norm_vals = (sal_values - min_v) / (max_v - min_v + 1e-6)

        for i, r in enumerate(regiones):
            r["priority"] = float(norm_vals[i])  # 0–1

        region_top = max(regiones, key=lambda r: r["priority"])

        regiones_salientes = [
            r for r in regiones if r["priority"] >= min_salience
        ]

        # ----------------------------
        # 5. Centro de la región top
        # ----------------------------
        cx = region_top["x"] + region_size // 2
        cy = region_top["y"] + region_size // 2

        # ----------------------------
        # 5.1. Obtener el color (RGB) de la región más saliente
        # ----------------------------
        x0 = region_top["x"]
        y0 = region_top["y"]

        region_block = frame[y0:y0+region_size, x0:x0+region_size]

        # Reducir resolución del bloque para acelerar el conteo
        small = cv2.resize(region_block, (8, 8), interpolation=cv2.INTER_AREA)
        pixels = small.reshape(-1, 3)

        # Convertir a enteros
        pixels = pixels.astype(int)

        # Contar frecuencia de colores
        unique, counts = np.unique(pixels, axis=0, return_counts=True)
        dominant_color = tuple(unique[np.argmax(counts)])  # (R, G, B)

                
        # ----------------------------
        # 6. Construir infor_obj
        # ----------------------------
        info_obj = {
            "map": saliency_map,
            "regions": regiones,
            "regions_salientes": regiones_salientes,
            "top_region": region_top,
            "center_x": cx,
            "center_y": cy,
            "dominant_color_rgb": dominant_color

        }


        # ----------------------------
        # 7. Imprimir información (debug)
        # ----------------------------
        
        print("\n===== INFO OBJ SALIENCE =====")
        print(f"Top region: {region_top}")
        print(f"Saliencia: {region_top['priority']:.3f}")
        print(f"Coordenadas del foco: ({cx}, {cy})")
        print(f"Regiones salientes detectadas: {len(regiones_salientes)}")
        print(f"Color promedio detectado: {str(dominant_color)}")
        print("================================\n")
        
        # ----------------------------
        # 8. Visualización
        # ----------------------------
        vis = frame.copy()

        # Dibujar todas las regiones salientes
        for r in regiones_salientes:
            cv2.rectangle(
                vis,
                (r["x"], r["y"]),
                (r["x"] + region_size, r["y"] + region_size),
                (0, 255, 0),
                1
            )

        # Dibujar región top
        cv2.circle(vis, (cx, cy), region_size * 2, (0, 255, 0), 2)

        heatmap_vis = cv2.normalize(saliency_map, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)
        heatmap_vis = cv2.applyColorMap(heatmap_vis, cv2.COLORMAP_JET)

        overlay = cv2.addWeighted(vis, 1 - alpha, heatmap_vis, alpha, 0)

        cv2.imshow("Saliencia humana", cv2.cvtColor(overlay, cv2.COLOR_RGB2BGR))
        cv2.waitKey(1)

        # ----------------------------
        # 9. Return con info_obj
        # ----------------------------
        return info_obj


    '''
    =================================================================
    ========= Get FRAME Camara Agente (Datos en CRUDO) ==============
    =================================================================
    '''

    def _check_frame_requests(self, task):
        """Verifica si hay solicitudes pendientes de frame y las procesa en el hilo principal."""
        if self.pending_frame_request:
            self.captured_frame = self._capture_camera_frame()
            self.pending_frame_request = False
        return Task.cont
    
    def _capture_camera_frame(self):
        """Captura lo que ve la cámara del agente y devuelve la imagen en formato RGB (numpy array)."""
        dr = self.agent_cam.node().getDisplayRegion(0)
        tex = dr.getScreenshot()
        if not tex:
            return None

        image = Image.frombytes("RGB", (tex.getXSize(), tex.getYSize()), tex.getRamImage().get_data())
        return np.array(image)  # ← Devuelve la imagen como arreglo RGB


    def handle_drop_blue_ball(self):
        """Ordena al agente soltar una bola azul y la añade al entorno si existe."""
        ball = self.agent.drop_blue_ball()
        if ball:
            self.apples.append(ball)

    def handle_drop_pink_ball(self):
        """Ordena al agente soltar una bola rosa si existe."""
        ball = self.agent.drop_pink_ball()
        if ball:
            self.apples.append(ball)

    def update_coord_text(self, pos):
        x, y, z = pos
        self.coord_text.setText(f"x: {x:.1f}, y: {y:.1f}, z: {z:.1f}")


    def start_rotate(self):
        """Inicia la rotación al presionar el botón izquierdo del mouse."""
        self.is_rotating = True
        if self.mouseWatcherNode.hasMouse():
            self.last_mouse_pos = (self.mouseWatcherNode.getMouseX(),
                                self.mouseWatcherNode.getMouseY())
    def stop_rotate(self):
        """Detiene la rotación al soltar el botón izquierdo."""
        self.is_rotating = False
        self.last_mouse_pos = None

    def update_camera_rotation(self, task):
        """Actualiza el ángulo de la cámara mientras el usuario arrastra el mouse."""
        if self.is_rotating and self.mouseWatcherNode.hasMouse():
            x, y = self.mouseWatcherNode.getMouseX(), self.mouseWatcherNode.getMouseY()
            if self.last_mouse_pos is not None:
                dx = x - self.last_mouse_pos[0]
                dy = y - self.last_mouse_pos[1]
                self.angle_x += dx * 100     # sensibilidad horizontal
                self.angle_y -= dy * 100     # sensibilidad vertical
                self.angle_y = max(10, min(80, self.angle_y))  # límites verticales

                # Calculamos la nueva posición orbital de la cámara
                radius = self.cam_height
                cx, cy = self.grid_size / 2, self.grid_size / 2
                rad = self.angle_x * (3.1416 / 180)
                self.cam.setPos(cx + radius * np.sin(rad),
                                cy - radius * np.cos(rad),
                                radius * np.sin(np.radians(self.angle_y)))
                self.cam.lookAt(cx, cy, 0)

            self.last_mouse_pos = (x, y)
        return Task.cont


    def adjust_zoom(self, direction):
        """Permite hacer zoom acercando o alejando la cámara."""
        self.cam_height += direction
        self.cam_height = max(4, min(25, self.cam_height))  # límites del zoom
        self.cam.setZ(self.cam_height)

    # -------------------------------
    # Crear tablero de ajedrez plano
    # -------------------------------
    def create_chessboard(self):
        cm = CardMaker("tile")
        cm.setFrame(0, 1, 0, 1)
        for x in range(self.grid_size):
            for y in range(self.grid_size):
                tile = self.render.attachNewNode(cm.generate())
                tile.setPos(x, y, 0)
                tile.setHpr(0, -90, 0)  # Girar plano para que quede horizontal
                color = Vec4(1, 1, 1, 1) if (x + y) % 2 == 0 else Vec4(0.625, 0.823, 0.929, 0)
                tile.setColor(color)

    
    # -------------------------------
    # Colocar manzanas de colores
    # -------------------------------

    def add_apple(self, color: Vec4, categoria = "1",  x=None, y=None):
        """Crea una manzana en una posición aleatoria o especificada."""
        if x is None:
            x = randint(0, self.grid_size - 1)
        if y is None:
            y = randint(0, self.grid_size - 1)

        # Crear la manzana con categoría y propiedades por defecto
        apple = Apple(
            loader=self.loader,
            render=self.render,
            color=color,
            categoria = categoria
        )

        apple.set_position(x, y,0.2)
        print("La funcionalidad es: "+ apple.getFuncionalidad())
        self.apples.append(apple)
        
        return apple
    
    '''
    =================================================================
    ============== Get Visisble Apples (SIMBOLICO) ==================
    =================================================================
    Si el centro de la manzana esta entro de la fovea
    def get_visible_apples(self):
        """Devuelve las manzanas dentro del campo visual del agente."""
        visible_apples = []
        
        agent_pos = self.agent.model.getPos(self.render)
        agent_forward = self.agent.model.getQuat(self.render).getForward()
        
        fov = math.radians(60)   # ángulo del campo de visión (mismo que la cámara)
        max_dist = 10.0          # distancia máxima de percepción

        for apple in self.apples:
            apple_pos = apple.model.getPos(self.render)
            to_apple = apple_pos - agent_pos
            distance = to_apple.length()
            if distance > max_dist:
                continue

            to_apple.normalize()
            dot = agent_forward.dot(to_apple)
            if dot < 0:
                continue  # está detrás del agente

            angle = math.acos(dot)
            if angle <= fov / 2:
                visible_apples.append(str(apple))  # usa el __repr__ de Apple

        if not visible_apples:
            return "No visible apples"
        return "; ".join(visible_apples)
    '''



    def set_num_element_relevant(self, new_value):
        """Modifica el valor de 'num' en numElementRelevant y lo guarda en el archivo JSON."""
        # 1. Leer JSON actual
        with open(self.thresholds_path, "r") as f:
            data = json.load(f)

        # 2. Cambiar el valor deseado
        data["numElementRelevant"]["num"] = str(new_value)

        # 3. Guardar nuevamente
        with open(self.thresholds_path, "w") as f:
            json.dump(data, f, indent=2)

        return True
    
    def set_ColorPriority(self, color, new_value):
        """Modifica el valor de 'priority' del color indicado."""
        
        with open(self.thresholds_path, "r") as f:
            data = json.load(f)

        if color not in data:
            raise ValueError(f"Color '{color}' no existe en thresholds.json")

        data[color]["priority"] = str(new_value)

        with open(self.thresholds_path, "w") as f:
            json.dump(data, f, indent=2)

        return True



    #Conque solo una parte aparezca de la manzana :)

    def get_visible_apples(self):
        visible_apples = []

        agent_pos = self.agent.model.getPos(self.render)
        agent_forward = self.agent.model.getQuat(self.render).getForward()

        fov = math.radians(60)
        max_dist = 20.0

        for apple in self.apples:
            # Proteger acceso a .model (NodePath) si apple es un dict
            try:
                bounds = apple.model.getBounds()
                center = bounds.getCenter()
                radius = bounds.getRadius()
                center_world = apple.model.getPos(self.render)
            except AttributeError:
                # Si es dict, usar la posición almacenada
                if isinstance(apple, dict) and "pos" in apple:
                    center_world = Vec3(*apple["pos"])
                    radius = 0.5  # valor por defecto
                else:
                    continue  # saltar si no es compatible

            vec = center_world - agent_pos
            distance = vec.length()

            if distance - radius > max_dist:
                continue

            vec_norm = vec.normalized()
            dot = agent_forward.dot(vec_norm)

            if dot < -radius / distance:
                continue

            dot = max(-1.0, min(1.0, dot))
            ratio = max(-1.0, min(1.0, radius / distance))
            angle_to_center = math.acos(dot)
            angular_radius = math.asin(ratio)

            if angle_to_center <= fov / 2 + angular_radius:
                # Obtener color
                try:
                    color = [
                        apple.color.x,
                        apple.color.y,
                        apple.color.z,
                        apple.color.w
                    ]
                except AttributeError:
                    color = apple.get("color", [1,1,1,1])

                try:
                    pos = apple.model.getPos(self.render)
                    pos_list = [pos.x, pos.y, pos.z]
                except AttributeError:
                    pos_list = apple.get("pos", [0,0,0])

                visible_apples.append({
                    "distance": distance,
                    "color": color,
                    "categoria": getattr(apple, "categoria", "1"),
                    "funcionalidad": getattr(apple, "funcionalidad", "alimento"),
                    "pos": pos_list
                })

        if not visible_apples:
            return json.dumps({"visible": False, "apples": []})

        visible_apples.sort(key=lambda a: a["distance"])
        return json.dumps({"visible": True, "apples": visible_apples})
    
    def avoid_enemy_agent(self):
        self.agent.move_to_target(2, 2, 0.3)



    def return_sensors_information(self):
            import json

            # Reutilizar get_visible_apples()
            try:
                visibles_json = json.loads(self.get_visible_apples())
            except Exception as e:
                print("Error obteniendo manzanas visibles:", e)
                visibles_json = {"visible": False, "apples": []}

            # Inventario
            inventory = {"count": len(self.agent.inventory)}

            if self.numThresholds == 0:
                info_objeto = {
                "x": None,  
                "y": None,
                "radio": None,
                "color": None,
                "priority": 0.0}
                self.ultimo_json_foco = json.dumps(info_objeto)
        
                important_apple = json.loads(self.ultimo_json_foco)

            # Manzana importante
            if self.ultimo_json_foco is None:
                important_apple = None  # o {}
            else:
                # Si está como string, convertir a dict
                if isinstance(self.ultimo_json_foco, str):
                    try:
                        important_apple = json.loads(self.ultimo_json_foco)
                    except:
                        important_apple = None
                else:
                    important_apple = self.ultimo_json_foco

            healthAgent = {"percent": self.agent.health}

            energyAgent = {"percent": self.agent.energy}

            # energySpentPerPoint
            energySpendAgent = {"total": self.agent.energy_spent}

            #urgencytohelp
            urgencytohelp = {"level": self.agent.urgencyLeveltoHelp}

            # weakProductivity
            weakProductivity = {"count": self.agent.weakProductivity}

            #inventorytohelp
            inventorytohelp = {"numPinkBall": len(self.agent.pinkInventory)}

            #inventorytohelp
            avalibleToHelp = {"avalibleToHelp": self.pink_active}

            # Combinar todo
            sensors_info = {
            "inventory": inventory,
            "visible_apples": visibles_json,
            "important_apple": important_apple,
            "healthAgent": healthAgent,
            "energyhAgent": energyAgent,
            "energySpendAgent": energySpendAgent,
            "urgencyToHelp": urgencytohelp,
            "weakProductivity": weakProductivity,
            "inventorytohelp": inventorytohelp,
            "isAvalibleToHelp": avalibleToHelp,
            "energyPerBallPerPoint": {
                "blue": {
                    "num": self.agent.numBallBluePerPointF,
                    "total": self.agent.energyPerBallBluePerPoint
                },
                "yellow": {
                    "num": self.agent.numPerBallYellowPerPointF,
                    "total": self.agent.energyPerBallYellowPerPoint
                }
            }
}


            return json.dumps(sensors_info)
            

    # -------------------------------
    # TCP Server -Java
    # -------------------------------
    #def start_server(self, host="localhost", port=5050):
    def start_server(self, host="0.0.0.0", port=5050):
        server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server.bind((host, port))
        server.listen(1)
        print(f"[Server Running] Listening on port: {host}:{port}")

        def handle_client(conn, addr):
            print(f"[Connection established with: ] {addr}")
            while True:
                try:
                    data = conn.recv(1024).decode('utf-8')
                    if not data:
                        break
                    data = data.strip()
                    print(f"Mensaje recibido: {data}")
                    response = self.handle_command(data)
                    conn.sendall((response + "\n").encode('utf-8'))  # <-- aquí el cambio
                except Exception as e:
                    print(f"Error: {e}")
                    break
            conn.close()


        # Hilo que escucha conexiones sin bloquear el juego
        thread = threading.Thread(target=self._accept_connections, args=(server, handle_client))
        thread.daemon = True
        thread.start()

    def _accept_connections(self, server, handler):
        while True:
            conn, addr = server.accept()
            thread = threading.Thread(target=handler, args=(conn, addr))
            thread.daemon = True
            thread.start()
    
    def handle_drop_pink_ball(self):
        ball = self.agent.drop_pink_ball()

        if ball:
            self.apples.append(ball)
            

    def handle_command(self, command):
        """Procesa los comandos que llegan desde Java."""
        print(command)
        parts = command.strip().split()
        cmd = parts[0].upper()

        if cmd == "CREATE_AGENT":
            # Permite mover el agente al punto indicado
            if len(parts) >= 4:
                x, y, z = map(float, parts[1:4])
                self.agent.setPos(x, y, z)
                return "Agent creado correctamente"
            return "Error: faltan parámetros"

        elif cmd == "ADD_APPLE":
            # Crear manzana roja por defecto
            r, g, b, a = 1, 0, 0, 1
            x, y = randint(0, self.grid_size-1), randint(0, self.grid_size-1)
            apple = self.add_apple(Vec4(r, g, b, a), x=x, y=y)  # modificado para devolver el nodo
            # Enviar de vuelta la posición al cliente Java
            pos_info = f"{apple.getX()} {apple.getY()} {1}"  # z siempre 1
            return pos_info
        
        elif cmd == "ADD_APPLE_RANDOM":
            # Crear manzana roja por defecto
            # Selecciona color aleatorio: rojo, verde o azul
            color = choice([
                Vec4(1, 0, 0, 1),  # rojo
                Vec4(0, 1, 0, 1),  # verde
                Vec4(0, 0, 1, 1),  # azul
                Vec4(1, 0.2, 0.6, 1),  # rosa
            ])
            x, y = randint(0, self.grid_size-1), randint(0, self.grid_size-1)
            apple = self.add_apple(color, x=x, y=y)  # modificado para devolver el nodo
            # Enviar de vuelta la posición al cliente Java
            pos_info = f"{apple.getX()} {apple.getY()} {1}"  # z siempre 1
            return pos_info
        
        elif cmd == "ADD_APPLE_RETURN_ALL_APPLES":
            # Crear manzana roja por defecto
            # Selecciona color aleatorio: rojo, verde o azul
            color = choice([
                Vec4(1, 0, 0, 1),  # rojo
                Vec4(0, 1, 0, 1),  # verde
                Vec4(0, 0, 1, 1),  # azul
                Vec4(1, 1, 0, 1),  # Amarilla
                Vec4(1, 0, 0.5, 1),  # rosa
            ])
            x, y = randint(0, self.grid_size - 1), randint(0, self.grid_size - 1)
            apple = self.add_apple(color, x=x, y=y)  # Añadir nueva manzana

            # Construir una lista con la info de todas las manzanas disponibles
            apples_info = []
            for apple in self.apples:
                apples_info.append(str(apple))  # usa __repr__, ej: Apple(color=..., categoria=..., pos=...)

            # Unir todas las manzanas en una sola cadena separada por “;”
            all_apples_str = "; ".join(apples_info)

            # Devolver la información completa al cliente Java
            #return all_apples_str
            return "Apple added"

        elif cmd == "MOVE_TO_APPLE":
            if len(parts) >= 3:
                x, y = map(float, parts[1:3])
                self.agent.move_to_target(x, y, 0.3)  # z=1
                return f"Moviendo agente hacia ({x}, {y}, 0.3)"
            return "Error: faltan coordenadas"
        
        elif cmd == "GET_VISIBLE_APPLES":
            try:
                return self.get_visible_apples()
            except Exception as e:
                print("Error en GET_VISIBLE_APPLES:", e)
                return []
        
        elif cmd == "GET_IMPORTANT_APPLE":
            if self.ultimo_json_foco is None:
                return {"error": "Sin elemento relevante"}

            return self.ultimo_json_foco
        
        elif cmd == "GET_INVENTARIO":

            return json.dumps({
                "count": len(self.agent.inventory)
            })
        
        elif cmd == "GET_SENSORS_INFORMATION":
            try:
                return self.return_sensors_information()
            except Exception as e:
                print("Error en GET_SENSORS_INFORMATION:", e)
                return json.dumps({
                    "inventory": {"count": 0},
                    "visible_apples": {"visible": False, "apples": []},
                    "importantSETCOLORPRIORTY_apple": None
                })
    
        elif cmd == "GET_CAMERA_FRAME":
            self.pending_frame_request = True
            # Esperar a que el hilo principal capture el frame
            while self.pending_frame_request:
                time.sleep(0.05)
            return self.captured_frame or "Error: no frame"
        
        elif cmd == "START_TURN_LEFT":
            self.agent.set_turn("left", True)
            return "Turning left"

        elif cmd == "STOP_TURN_LEFT":
            self.agent.set_turn("left", False)
            return "Stopped turning left"
        
        elif cmd == "SET_TURN_SPEED":
            try:
                new_speed = float(parts[1])
                self.agent.set_turn_speed(new_speed)
                return f"Turn speed updated to {new_speed}"
            except:
                return "Error: use SET_TURN_SPEED <float>"

                
        elif cmd == "NUMBER_RELEVANT_ITEMS":
            try:
                num = int(parts[1])
                self.set_num_element_relevant(num)
                return f"Numero relevante actualizado a {num}"
            except:
                return "Error: formato incorrecto en NUMBER_RELEVANT_ITEMS"
        
        elif cmd == "SETCOLORPRIORTY":
            try:
                color = parts[1]      # red, green, blue, orange
                new_value = parts[2]  # 0.8, 1.0, 0.5...

                self.set_ColorPriority(color, new_value)
                return f"Prioridad de {color} actualizada a {new_value}"
            except Exception as e:
                return f"Error en SETCOLORPRIORTY: {e}"
    

        elif cmd == "FEEDHAPPY":
            # Llama al método del agente para arrojar la bola azul
            #self.set_num_element_relevant(0)
            self.agent.feedHappy(self.happy_agent, drop_callback=self.handle_drop_blue_ball)  
            #self.set_num_element_relevant(1)
            return "1"
        elif cmd == "FEEDWEAKAGENT":
            self.agent.feedWeakAgent(
                self.weakAgent,
                drop_callback=self.handle_drop_pink_ball
            )
            return "1"

        elif cmd == "AVOIDENEMYAGENT":
            print("Comando recibido: AVOIDENEMYAGENT")
            self.avoid_enemy_agent()
            print("Complete: AVOIDENEMYAGENT")
            
        return "Comando no reconocido"

app = ChessEnvironment()

app.start_server()
app.run()
