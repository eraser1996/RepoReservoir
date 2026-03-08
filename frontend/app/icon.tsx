import { ImageResponse } from "next/og";

export const size = {
    width: 32,
    height: 32,
};

export const contentType = "image/png";

export default function Icon(): ImageResponse {
    return new ImageResponse(
        (
            <div
                style={{
                    width: "100%",
                    height: "100%",
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "center",
                    background: "linear-gradient(135deg, #1141a8 0%, #1d8f90 100%)",
                    color: "white",
                    fontSize: 18,
                    fontWeight: 700,
                    fontFamily: "Segoe UI, sans-serif",
                }}>
                RR
            </div>
        ),
        size,
    );
}
