import Image from "next/image";
import styles from "./atlas-header-brand.module.css";

export function AtlasHeaderBrand() {
  return (
    <div className={styles.brand}>
      <Image
        src="/atlas-jaguar-shield.svg"
        alt="ATLAS Jaguar Shield"
        width={52}
        height={52}
        priority
      />
      <div className={styles.copy}>
        <h1>ATLAS INTELLIGENCE</h1>
        <span>by JUST AI</span>
      </div>
    </div>
  );
}
