"""Template overrides are opt-in. The base renderer and input data stay unchanged."""


def install_series(ex, design, recipe):
    if recipe.get("cage"):
        import power_rack

        power_rack.install(ex, recipe)
    if recipe.get("adapter"):
        from refine import adapt
        adapt(ex, recipe, design)
    if recipe.get("cloth"):
        import refine_towel

        refine_towel.install(design)
    if recipe.get("fix") == "sun":
        from series_flow import Dog
        base = Dog.configure

        def configure(self):
            base(self)
            # The elbow closes and re-opens between two default correction
            # knots in this sequence. Evaluate the entire low-plank interval.
            self.correction_times = tuple(i/89 for i in range(34, 49))
        Dog.configure = configure
    elif recipe.get("fix") == "turn":
        from series_bells import Split
        base = Split.goblet
        if recipe.get("shoulder_pole"):
            from series_bells import Z

            attach = Split.attach

            def rotate_pole(self, side, position, axis, aim, pole, **kw):
                transverse = (self.joint("upperarm01", "L") - self.joint("upperarm01", "R")).normalized()
                sagittal = transverse.cross(Z).normalized()
                pole = transverse * pole[0] - sagittal * pole[1] + Z * pole[2]
                return attach(self, side, position, axis, aim, pole, **kw)

            Split.attach = rotate_pole

        def goblet(self, extend=0, drop=0):
            # Keep the bell centred with enough elbow clearance throughout the turn.
            if "spread" in recipe:
                from series_bells import Z

                axis = (self.joint("upperarm01", "L") - self.joint("upperarm01", "R")).normalized()
                f = axis.cross(Z).normalized()
                pos = self.shoulders() + f * (0.265 + extend + recipe["reach"]) - Z * (0.002 + drop)
                self.shared_pose(pos, axis, -Z, f + 0.18 * Z, (recipe["spread"], 0.21, -1))
            else:
                base(self, extend + recipe["reach"], drop)

        Split.goblet = goblet
    elif recipe.get("fix") == "roller":
        import rollers
        rollers.install()
    elif recipe.get("fix") == "platform":
        import platforms
        platforms.install()
    elif recipe.get("fix") == "gait":
        import gait
        gait.install(ex, design)
    elif recipe.get("fix") == "conditioning":
        import conditioning
        conditioning.install(ex, design)
    elif recipe.get("fix") == "elastic":
        import elastic
        elastic.install(ex, design)
    elif recipe.get("fix") == "mobility":
        import mobility
        mobility.install(ex, design)
    elif recipe.get("fix"):
        raise ValueError(recipe["fix"])


def install_v2(ex, recipe):
    import run_blender
    import series_blender

    if recipe.get("cage"):
        import power_rack

        power_rack.install(ex, recipe)
    if recipe.get("adapter"):
        from refine import adapt
        adapt(ex, recipe)
    if recipe.get("fix") in ("row_pair", "kneel"):
        import rows
        rows.install(ex, recipe)
    elif recipe.get("fix") == "horizontal":
        from horizontal import install
        install(ex)
    elif recipe.get("fix") == "loaded":
        from loaded import install
        install(ex, recipe)
    elif recipe.get("fix") == "rack":
        from linear import install_smith
        install_smith(ex, recipe)
    elif recipe.get("fix") == "sled":
        from linear import install_sled
        install_sled(ex)
    elif recipe.get("fix") in ("pendulum", "lat", "t_row", "iso_row"):
        import equipment
        equipment.install(ex, recipe)
    elif recipe.get("fix") in ("sweep", "smith", "sissy", "raise_seat", "press_variation"):
        import supports
        supports.install(ex, recipe)
    elif recipe.get("fix") == "jack":
        from conditioning import install_jack
        install_jack()
    elif recipe.get("fix"):
        raise ValueError(recipe["fix"])
    if recipe.get("poses"):
        import upper
        base = upper.build

        def build(*args):
            control, _, shadow, side_at = base(*args)
            poses = tuple(recipe["poses"])
            if len(poses) != 3 or not all(isinstance(f, int) and 1 <= f <= 90 for f in poses):
                raise ValueError(poses)
            return control, poses, shadow, side_at
        upper.build = build
    if recipe.get("balance_cross"):
        import refine_cross

        refine_cross.install(recipe)
    if "columns" in recipe:
        import cable_station
        cable_station.install(ex, recipe)
    if "view" in recipe:
        def camera(scene, shot):
            mesh = max((o for o in scene.objects if o.type == "MESH" and not o.hide_render),
                       key=lambda o: len(o.data.vertices))
            series_blender.compose(scene, mesh, recipe, (1, 19, 38), False)

        run_blender.apply_camera = camera
