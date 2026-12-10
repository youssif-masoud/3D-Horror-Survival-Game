#version 330 core
// Vertex shader: applies Model/View/Projection and passes data to the fragment shader.
layout (location = 0) in vec3 aPos;
layout (location = 1) in vec3 aNormal;
layout (location = 2) in vec3 aColor;
layout (location = 3) in float aMaterial;   // texture layer + 1 (0 = untextured)

uniform mat4 uModel;
uniform mat4 uView;
uniform mat4 uProjection;

out vec3 vWorldPos;
out vec3 vNormal;
out vec3 vColor;
out vec3 vLocalPos;                 // model-space position: textures stick to moving doors
out vec3 vLocalNormal;
flat out float vMaterial;

void main()
{
    vec4 world = uModel * vec4(aPos, 1.0);
    vWorldPos = world.xyz;
    vNormal = mat3(transpose(inverse(uModel))) * aNormal;
    vColor = aColor;
    vLocalPos = aPos;
    vLocalNormal = aNormal;
    vMaterial = aMaterial;
    gl_Position = uProjection * uView * world;
}
