package com.mobileagent.platform

import groovy.xml.XmlSlurper
import org.gradle.api.DefaultTask
import org.gradle.api.Plugin
import org.gradle.api.Project
import org.gradle.api.tasks.TaskAction
import org.gradle.api.tasks.InputDirectory
import org.gradle.api.tasks.Optional
import org.gradle.api.tasks.PathSensitive
import org.gradle.api.tasks.PathSensitivity

class AgentReadyPlugin implements Plugin<Project> {
    void apply(Project project) {
        project.tasks.register('agentReadyCheck', AgentReadyCheckTask) { sourceDir = project.file('src/main/res') }
    }
}

abstract class AgentReadyCheckTask extends DefaultTask {
    @InputDirectory
    @Optional
    @PathSensitive(PathSensitivity.RELATIVE)
    File sourceDir

    @TaskAction
    void check() {
        if (!sourceDir?.exists()) {
            logger.lifecycle('Agent Ready: no Android resource directory found')
            return
        }
        def errors = []
        sourceDir.eachFileRecurse { file ->
            if (!file.name.endsWith('.xml')) return
            try {
                def root = new XmlSlurper(false, false).parse(file)
                root.depthFirst().each { node ->
                    def name = node.name().toString()
                    def attrs = node.attributes()
                    if (['Button', 'ImageButton', 'TextView', 'EditText', 'CheckBox', 'Switch'].contains(name)) {
                        if (!attrs['android:id'] && !attrs['android:contentDescription'] && !attrs['android:text']) {
                            errors << file.toString() + ': interactive or visible node lacks id, contentDescription, or text'
                        }
                    }
                    if (name == 'EditText' && !attrs['android:hint'] && !attrs['android:contentDescription']) {
                        errors << file.toString() + ': EditText lacks hint or contentDescription'
                    }
                }
            } catch (Exception ignored) {
                errors << file.toString() + ': invalid XML'
            }
        }
        if (errors) throw new IllegalStateException('Agent Ready checks failed:\n' + errors.join('\n'))
        logger.lifecycle('Agent Ready: checks passed')
    }
}
