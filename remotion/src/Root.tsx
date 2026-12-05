import { Composition } from "remotion";
import { Intro } from "./scenes/Intro";
import { FPS, HEIGHT, WIDTH } from "./theme";

export const Root: React.FC = () => (
  <Composition
    id="BuildPcIntro" component={Intro} width={WIDTH} height={HEIGHT} fps={FPS} durationInFrames={FPS * 4}
    defaultProps={{ title: "BUILD PC", subtitle: "THEO KIỂU SĂN SALE" }}
  />
);
