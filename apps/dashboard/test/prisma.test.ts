import { describe, expect, it } from "vitest";

import { prisma } from "@/lib/prisma";

describe("prisma client", () => {
  it("is instantiable", () => {
    expect(prisma).toBeDefined();
  });
});
