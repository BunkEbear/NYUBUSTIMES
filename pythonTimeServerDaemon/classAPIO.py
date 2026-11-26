#import passiogo

import os
import time
import json

from pathlib import Path
from PIL import Image
import requests

from passiogo_fix import passiogo

from lineListMakeSelect import kmz_route_points
from bus5stop import find_bus_path



system = passiogo.getSystemFromID(1007)

script_dir = os.path.dirname(os.path.abspath(__file__))
files = os.listdir(os.path.join(script_dir, "routeMaps"))

COLOR_DIR = os.path.join(script_dir, "colorReferenceSaves")

API_URL = "http://127.0.0.1:58008/drive-time/" 

ACCEPTEDROUTES = ["A","B","C","E","F","G","W"]


# All system alerts
#alerts = system.getSystemAlerts()





class stop:
#return stop object, containing all the info, presumably a django server will be making this info available...
    def __init__(self, stopName):
        #sanity check
        thisWayToTheExist = False
        for stop in system.getStops():
            if stop.name == stopName:
                thisWayToTheExist = True
                self.stop = stop

        if not(thisWayToTheExist):
            print("THIS STOP DOES NOT FUCKING EXIST AND YOU ARE GOING TO DIE!!!")



        self.fullStop = system.getStops()


        #get routes with stop on it
        self.routes = self.get_matching_routes(stopName)
        #add route paths to the route object stored in this stop object
        for routeObject in self.routes:


            routeObject.colorHexCode = self.getRouteColor(routeObject.name)

            routeObject.polyLinePath = self.getRoutePaths(routeObject.name)                

            #whatever at least we do it only once
            routeObject.busses = []
            routeObject.busPaths = []
            routeObject.busTimes = []

            if routeObject.polyLinePath == False:
                self.routes.remove(routeObject)

            


        #get busses on those routes
        self.getBusses()
        #adds the corresponding busses to the route objects


    #GET ROUTES
    def get_matching_routes(self, selected_stop):
        matching_routes = []

        for route in system.getRoutes():

            if not(route.name[-1] in ACCEPTEDROUTES):
                continue

            for stop in route.getStops():
                if stop.name == selected_stop:   #THE FUNCTION IN QUESTION
                    matching_routes.append(route)
                    break

        return matching_routes
        #returns a list of objects



    def getRouteColor(self, routeName):
        # route names end like 'route B', reference images are named 'B.png'
        path = os.path.join(COLOR_DIR, routeName[-1] + ".png")

        try:
            with Image.open(path) as img:
                img = img.convert("RGB")
                width, height = img.size
                r, g, b = img.getpixel((width // 2, height // 2))
        except FileNotFoundError:
            print(f"No color reference image for {routeName!r} at {path}")

            return f"#{99:02x}{121:02x}{56:02x}"

            #return None

        return f"#{r:02x}{g:02x}{b:02x}"




    def getRoutePaths(self, routeName):
        
        #fo route in route band for band 
        matching_files = [file for file in files if file[0] == routeName[-1]]
        #oh yeah i should actually explain this if it isnt obvious: the files start with like 'B route', and the names end like 'route B'
        if len(matching_files) != 1:
            #raise ValueError(
            #    f"Expected one route map for {routeName}, found {matching_files}"
            #)
        
            print("no Bus Route YET")

            return False

        
        file = matching_files[0]

        return kmz_route_points(os.path.join(script_dir, "routeMaps/" + file), self.stop.name)


    #updates the list
    def getBusses(self):

        for route in self.routes:
            route.busses.clear()
            route.busPaths.clear()
            route.busTimes.clear()

        for bus in system.getVehicles():
            for route in self.routes:
                #theres a better way than reading this list a bunch of times but whatever
                if bus.routeName == route.name:
                    route.busses.append(bus)
                    #this is how we save busses now

                    route.busPaths.append(find_bus_path(float(bus.latitude), float(bus.longitude), float(bus.calculatedCourse), route.polyLinePath))

        self.updateTimes()
        return(self.routes)






    def updateTimes(self):

        for route in self.routes:
            for pointList in route.busPaths:

                route_points = [
                    (point[1], point[0])
                    for point in pointList
                    if isinstance(point, tuple)
                ]
                if len(route_points) < 2:
                    continue

                origin, destination = route_points[0], route_points[-1]

                try:
                    response = requests.get(
                        API_URL,
                        params={
                            "lat1": origin[0], "lon1": origin[1],
                            "lat2": destination[0], "lon2": destination[1],
                        },
                        timeout=15,
                    )
                    response.raise_for_status()
                    thisBussesTime = float(response.text)
                except (requests.RequestException, ValueError) as e:
                    print(f"time API failed: {e}")
                    continue

                thisBussesTime += pointList.count("STOP") * 3
                time.sleep(0.3)

                route.busTimes.append(thisBussesTime)







if __name__ == "__main__":
    stOpject = stop("Gramercy Green")

    for route in stOpject.routes:
        print(route.busTimes)
