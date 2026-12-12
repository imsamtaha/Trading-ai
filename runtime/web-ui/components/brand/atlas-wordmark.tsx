import Image from "next/image";

export function AtlasWordmark() {
  return (
    <div className="atlas-wordmark">
      <Image src="/atlas-jaguar-shield.svg" alt="ATLAS Jaguar Shield" width={512} height={512} unoptimized priority />
    </div>
  );
}
